"""
AI usage collector service.
Pulls token usage from OpenAI, Anthropic, Gemini APIs for projects.
"""
import os
import logging
from datetime import datetime, date, timedelta
from typing import Optional

import httpx

logger = logging.getLogger(__name__)


def get_project_api_key(project, provider: str) -> Optional[str]:
    """
    Resolve API key for a project. Priority order:
    1. project.ai_api_key (stored encrypted in DB during onboarding)
    2. Per-project env var: OPENAI_API_KEY_{SLUG}
    3. Global env var: OPENAI_API_KEY
    """
    from services.ssh_collector import decrypt_key

    # 1. Check DB-stored key
    if hasattr(project, 'ai_api_key') and project.ai_api_key:
        try:
            return decrypt_key(project.ai_api_key)
        except Exception:
            pass

    # 2 & 3. Fall back to env vars
    slug = project.slug if hasattr(project, 'slug') else str(project)
    slug_upper = slug.upper().replace("-", "_")
    provider_lower = provider.lower()

    if provider_lower == "openai":
        per_project = os.getenv(f"OPENAI_API_KEY_{slug_upper}")
        return per_project or os.getenv("OPENAI_API_KEY")
    elif provider_lower == "anthropic":
        per_project = os.getenv(f"ANTHROPIC_API_KEY_{slug_upper}")
        return per_project or os.getenv("ANTHROPIC_API_KEY")
    elif provider_lower == "gemini":
        per_project = os.getenv(f"GEMINI_API_KEY_{slug_upper}")
        return per_project or os.getenv("GEMINI_API_KEY")
    return None


async def pull_openai_usage(project, start_date: str, end_date: str, db) -> int:
    """
    Pull OpenAI usage via the Organization Usage API (Dec 2024+).
    Endpoint: GET /v1/organization/usage/completions
    Requires an Admin API key (platform.openai.com/settings/organization/admin-keys).
    Falls back to legacy /v1/usage endpoint for older keys.
    """
    from models import AIUsageRecord
    from services.carbon_calculator import calculate_ai_co2

    api_key = get_project_api_key(project, "openai")
    if not api_key or api_key.startswith("sk-placeholder"):
        logger.warning(f"No valid OpenAI API key for project {project.slug}")
        return 0

    start_dt = datetime.strptime(start_date, "%Y-%m-%d")
    end_dt = datetime.strptime(end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
    start_ts = int(start_dt.timestamp())
    end_ts = int(end_dt.timestamp())
    records_created = 0

    async with httpx.AsyncClient(timeout=30.0) as client:
        headers = {"Authorization": f"Bearer {api_key}"}

        # ── Try new Organization Usage API ────────────────────────────────────
        try:
            resp = await client.get(
                "https://api.openai.com/v1/organization/usage/completions",
                headers=headers,
                params={
                    "start_time": start_ts,
                    "end_time": end_ts,
                    "bucket_width": "1d",
                    "group_by[]": "model",
                    "limit": 100,
                },
            )
            logger.info(f"New OpenAI usage API status: {resp.status_code}")

            if resp.status_code == 200:
                data = resp.json()
                for bucket in data.get("data", []):
                    bucket_start = bucket.get("start_time", 0)
                    day_str = datetime.utcfromtimestamp(bucket_start).strftime("%Y-%m-%d")
                    for result in bucket.get("results", []):
                        model = result.get("model") or "unknown"
                        inp = result.get("input_tokens", 0) or 0
                        out = result.get("output_tokens", 0) or 0
                        if inp == 0 and out == 0:
                            continue
                        existing = db.query(AIUsageRecord).filter(
                            AIUsageRecord.project_id == project.id,
                            AIUsageRecord.date == day_str,
                            AIUsageRecord.model_name == model,
                        ).first()
                        if existing:
                            existing.input_tokens = inp
                            existing.output_tokens = out
                            existing.total_tokens = inp + out
                            existing.co2_kg = calculate_ai_co2(model, inp, out)
                        else:
                            db.add(AIUsageRecord(
                                project_id=project.id,
                                date=day_str,
                                model_name=model,
                                input_tokens=inp,
                                output_tokens=out,
                                total_tokens=inp + out,
                                co2_kg=calculate_ai_co2(model, inp, out),
                            ))
                            records_created += 1
                db.commit()
                logger.info(f"OpenAI new API: {records_created} records for {project.slug}")
                return records_created

            elif resp.status_code == 403:
                logger.warning(
                    f"OpenAI new usage API 403 for {project.slug}. "
                    "Requires Admin API key — regular sk-proj-... keys are rejected. "
                    "Generate one at platform.openai.com/settings/organization/admin-keys"
                )
            elif resp.status_code == 401:
                logger.warning(f"OpenAI API key unauthorised for {project.slug}")
                return 0
            else:
                logger.warning(f"OpenAI new API {resp.status_code}: {resp.text[:200]}")

        except Exception as e:
            logger.error(f"Error calling new OpenAI usage API: {e}")

        # ── Fallback: legacy /v1/usage (still works for some org keys) ────────
        logger.info("Trying legacy OpenAI /v1/usage endpoint as fallback")
        current = start_dt.date()
        end_date_obj = end_dt.date()
        while current <= end_date_obj:
            date_str = current.strftime("%Y-%m-%d")
            try:
                resp = await client.get(
                    "https://api.openai.com/v1/usage",
                    headers=headers,
                    params={"date": date_str},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    model_usage: dict = {}
                    for item in data.get("data", []):
                        model = item.get("snapshot_id", "unknown")
                        inp = item.get("n_context_tokens_total", 0)
                        out = item.get("n_generated_tokens_total", 0)
                        if model not in model_usage:
                            model_usage[model] = {"input": 0, "output": 0}
                        model_usage[model]["input"] += inp
                        model_usage[model]["output"] += out
                    for model, tokens in model_usage.items():
                        if tokens["input"] == 0 and tokens["output"] == 0:
                            continue
                        existing = db.query(AIUsageRecord).filter(
                            AIUsageRecord.project_id == project.id,
                            AIUsageRecord.date == date_str,
                            AIUsageRecord.model_name == model,
                        ).first()
                        if not existing:
                            db.add(AIUsageRecord(
                                project_id=project.id,
                                date=date_str,
                                model_name=model,
                                input_tokens=tokens["input"],
                                output_tokens=tokens["output"],
                                total_tokens=tokens["input"] + tokens["output"],
                                co2_kg=calculate_ai_co2(model, tokens["input"], tokens["output"]),
                            ))
                            records_created += 1
                elif resp.status_code == 401:
                    logger.warning("OpenAI legacy API key invalid")
                    break
            except Exception as e:
                logger.error(f"Legacy OpenAI usage error for {date_str}: {e}")
            current += timedelta(days=1)

    db.commit()
    logger.info(f"OpenAI legacy fallback: {records_created} records for {project.slug}")
    return records_created


async def pull_anthropic_usage(project, start_date: str, end_date: str, db) -> int:
    """Pull Anthropic usage data."""
    from models import AIUsageRecord
    from services.carbon_calculator import calculate_ai_co2

    api_key = get_project_api_key(project, "anthropic")
    if not api_key:
        return 0

    start = datetime.strptime(start_date, "%Y-%m-%d").date()
    end = datetime.strptime(end_date, "%Y-%m-%d").date()
    records_created = 0

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            resp = await client.get(
                "https://api.anthropic.com/v1/usage",
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                },
                params={
                    "start_time": f"{start_date}T00:00:00Z",
                    "end_time": f"{end_date}T23:59:59Z",
                },
            )
            if resp.status_code == 200:
                data = resp.json()
                for item in data.get("data", []):
                    model = item.get("model", "unknown")
                    date_val = item.get("timestamp", "")[:10]
                    if not date_val:
                        continue

                    inp = item.get("input_tokens", 0)
                    out = item.get("output_tokens", 0)

                    existing = db.query(AIUsageRecord).filter(
                        AIUsageRecord.project_id == project.id,
                        AIUsageRecord.date == date_val,
                        AIUsageRecord.model_name == model,
                    ).first()
                    if existing:
                        continue

                    co2 = calculate_ai_co2(model, inp, out)
                    record = AIUsageRecord(
                        project_id=project.id,
                        date=date_val,
                        model_name=model,
                        input_tokens=inp,
                        output_tokens=out,
                        total_tokens=inp + out,
                        co2_kg=co2,
                    )
                    db.add(record)
                    records_created += 1
        except Exception as e:
            logger.error(f"Error pulling Anthropic usage: {e}")

    db.commit()
    return records_created


async def pull_ai_usage_for_project(project, start_date: str, end_date: str, db) -> int:
    """Pull AI usage based on project's AI provider."""
    provider = (project.ai_provider or "none").lower()
    if provider == "openai":
        return await pull_openai_usage(project, start_date, end_date, db)
    elif provider == "anthropic":
        return await pull_anthropic_usage(project, start_date, end_date, db)
    else:
        logger.info(f"No AI provider configured for project {project.slug}")
        return 0


async def pull_last_30_days(project, db) -> int:
    """Pull last 30 days of AI usage (called on project onboard)."""
    end_date = datetime.utcnow().strftime("%Y-%m-%d")
    start_date = (datetime.utcnow() - timedelta(days=30)).strftime("%Y-%m-%d")
    return await pull_ai_usage_for_project(project, start_date, end_date, db)
