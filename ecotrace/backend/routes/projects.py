import re
from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from database import get_db
from models import Alert, AIUsageRecord, DeveloperRecord, DockerMetricRecord, Project, Server
from schemas import (
    AlertRead,
    AIModelBreakdown,
    CategoryBreakdown,
    DashboardData,
    MonthlySummary,
    MonthlyTrend,
    ProjectCreate,
    ProjectOnboardCreate,
    ProjectRead,
    ProjectUpdate,
    TopEmissionDay,
)
from services.carbon_calculator import get_equivalencies
from services.ssh_collector import encrypt_key

router = APIRouter()


def generate_slug(name: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9\s]", "", name)
    slug = re.sub(r"\s+", "_", slug.strip())
    return slug.upper()


def ensure_unique_slug(db: Session, base_slug: str, exclude_id: Optional[int] = None) -> str:
    slug = base_slug
    counter = 1
    while True:
        q = db.query(Project).filter(Project.slug == slug)
        if exclude_id:
            q = q.filter(Project.id != exclude_id)
        if not q.first():
            return slug
        slug = f"{base_slug}_{counter}"
        counter += 1


def get_month_co2(db: Session, project_id: int, month_str: str) -> dict:
    """Get total CO2 by category for a given month (YYYY-MM)."""
    infra = db.query(func.sum(DockerMetricRecord.co2_kg)).filter(
        DockerMetricRecord.project_id == project_id,
        func.strftime("%Y-%m", DockerMetricRecord.collected_at) == month_str,
    ).scalar() or 0.0

    ai = db.query(func.sum(AIUsageRecord.co2_kg)).filter(
        AIUsageRecord.project_id == project_id,
        func.strftime("%Y-%m", AIUsageRecord.pulled_at) == month_str,
    ).scalar() or 0.0

    dev = db.query(func.sum(DeveloperRecord.co2_kg)).filter(
        DeveloperRecord.project_id == project_id,
        DeveloperRecord.month_year == month_str,
    ).scalar() or 0.0

    return {"infrastructure": infra, "ai": ai, "developer": dev, "total": infra + ai + dev}


@router.get("/projects", response_model=List[ProjectRead])
def list_projects(db: Session = Depends(get_db)):
    projects = db.query(Project).order_by(Project.created_at.desc()).all()
    now = datetime.utcnow()
    current_month = now.strftime("%Y-%m")
    last_month = (now.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")

    result = []
    for proj in projects:
        curr = get_month_co2(db, proj.id, current_month)
        prev = get_month_co2(db, proj.id, last_month)

        total_curr = curr["total"]
        total_prev = prev["total"]
        trend_pct = 0.0
        if total_prev > 0:
            trend_pct = ((total_curr - total_prev) / total_prev) * 100

        unread = db.query(func.count(Alert.id)).filter(
            Alert.project_id == proj.id, Alert.is_read == False
        ).scalar() or 0

        pr = ProjectRead.model_validate(proj)
        pr.monthly_co2 = round(total_curr, 3)
        pr.trend_pct = round(trend_pct, 1)
        pr.unread_alerts = unread
        result.append(pr)
    return result


@router.post("/projects", response_model=ProjectRead)
def create_project(data: ProjectCreate, db: Session = Depends(get_db)):
    base_slug = generate_slug(data.name)
    slug = ensure_unique_slug(db, base_slug)

    encrypted_key = encrypt_key(data.ai_api_key) if data.ai_api_key else None

    project = Project(
        name=data.name,
        slug=slug,
        description=data.description,
        project_type=data.project_type,
        server_id=data.server_id,
        container_names=data.container_names,
        ai_provider=data.ai_provider,
        ai_api_key=encrypted_key,
    )
    db.add(project)
    db.commit()
    db.refresh(project)

    pr = ProjectRead.model_validate(project)
    pr.monthly_co2 = 0.0
    pr.trend_pct = 0.0
    pr.unread_alerts = 0
    return pr


@router.post("/projects/onboard", response_model=ProjectRead)
async def onboard_project(data: ProjectOnboardCreate, db: Session = Depends(get_db)):
    """
    Multi-step onboarding: creates Server (optional) + Project in one request,
    and optionally triggers a 30-day AI usage backfill.
    """
    # Step 2: Create server inline if provided
    server_id = None
    if data.server:
        s = data.server
        encrypted_ssh = encrypt_key(s.ssh_private_key) if s.ssh_private_key else None
        server = Server(
            nickname=s.nickname,
            ssh_host=s.ssh_host,
            ssh_port=s.ssh_port,
            ssh_username=s.ssh_username,
            ssh_private_key_encrypted=encrypted_ssh,
            instance_type=s.instance_type,
            cloud_region=s.cloud_region,
            cloud_provider=s.cloud_provider,
        )
        db.add(server)
        db.flush()
        server_id = server.id

    # Step 1+3: Create project
    base_slug = generate_slug(data.name)
    slug = ensure_unique_slug(db, base_slug)
    encrypted_api_key = encrypt_key(data.ai_api_key) if data.ai_api_key else None

    container_names = data.server.container_names if data.server else None

    project = Project(
        name=data.name,
        slug=slug,
        description=data.description,
        project_type=data.project_type,
        server_id=server_id,
        container_names=container_names,
        ai_provider=data.ai_provider or "none",
        ai_api_key=encrypted_api_key,
    )
    db.add(project)
    db.commit()
    db.refresh(project)

    # Step 3: Trigger 30-day AI usage backfill if requested
    if data.pull_last_30_days and data.ai_api_key and data.ai_provider and data.ai_provider != "none":
        try:
            from services.ai_usage_collector import pull_last_30_days
            await pull_last_30_days(project, db)
        except Exception:
            pass  # Non-blocking — project is created regardless

    pr = ProjectRead.model_validate(project)
    pr.monthly_co2 = 0.0
    pr.trend_pct = 0.0
    pr.unread_alerts = 0
    return pr


@router.get("/projects/{project_id}", response_model=ProjectRead)
def get_project(project_id: int, db: Session = Depends(get_db)):
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    now = datetime.utcnow()
    current_month = now.strftime("%Y-%m")
    last_month = (now.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")

    curr = get_month_co2(db, proj.id, current_month)
    prev = get_month_co2(db, proj.id, last_month)
    trend_pct = 0.0
    if prev["total"] > 0:
        trend_pct = ((curr["total"] - prev["total"]) / prev["total"]) * 100

    unread = db.query(func.count(Alert.id)).filter(
        Alert.project_id == proj.id, Alert.is_read == False
    ).scalar() or 0

    pr = ProjectRead.model_validate(proj)
    pr.monthly_co2 = round(curr["total"], 3)
    pr.trend_pct = round(trend_pct, 1)
    pr.unread_alerts = unread
    return pr


@router.put("/projects/{project_id}", response_model=ProjectRead)
def update_project(project_id: int, data: ProjectUpdate, db: Session = Depends(get_db)):
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")

    if data.name is not None:
        proj.name = data.name
        new_slug = ensure_unique_slug(db, generate_slug(data.name), exclude_id=project_id)
        proj.slug = new_slug
    if data.description is not None:
        proj.description = data.description
    if data.project_type is not None:
        proj.project_type = data.project_type
    if data.server_id is not None:
        proj.server_id = data.server_id
    if data.container_names is not None:
        proj.container_names = data.container_names
    if data.ai_provider is not None:
        proj.ai_provider = data.ai_provider
    if data.ai_api_key is not None:
        proj.ai_api_key = encrypt_key(data.ai_api_key) if data.ai_api_key else None

    db.commit()
    db.refresh(proj)

    now = datetime.utcnow()
    current_month = now.strftime("%Y-%m")
    curr = get_month_co2(db, proj.id, current_month)
    pr = ProjectRead.model_validate(proj)
    pr.monthly_co2 = round(curr["total"], 3)
    pr.trend_pct = 0.0
    pr.unread_alerts = 0
    return pr


@router.delete("/projects/{project_id}")
def delete_project(project_id: int, db: Session = Depends(get_db)):
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    db.delete(proj)
    db.commit()
    return {"message": "Project deleted"}


@router.get("/projects/{project_id}/dashboard", response_model=DashboardData)
def get_dashboard(
    project_id: int,
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
):
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")

    now = datetime.utcnow()
    since = now - timedelta(days=days)
    prev_since = since - timedelta(days=days)

    # ── Summary for the selected range ──────────────────────────────────────
    infra = db.query(func.sum(DockerMetricRecord.co2_kg)).filter(
        DockerMetricRecord.project_id == project_id,
        DockerMetricRecord.collected_at >= since,
    ).scalar() or 0.0

    ai = db.query(func.sum(AIUsageRecord.co2_kg)).filter(
        AIUsageRecord.project_id == project_id,
        AIUsageRecord.pulled_at >= since,
    ).scalar() or 0.0

    dev = db.query(func.sum(DeveloperRecord.co2_kg)).filter(
        DeveloperRecord.project_id == project_id,
        DeveloperRecord.uploaded_at >= since,
    ).scalar() or 0.0

    total = infra + ai + dev

    # Previous period for trend
    prev_infra = db.query(func.sum(DockerMetricRecord.co2_kg)).filter(
        DockerMetricRecord.project_id == project_id,
        DockerMetricRecord.collected_at >= prev_since,
        DockerMetricRecord.collected_at < since,
    ).scalar() or 0.0

    prev_ai = db.query(func.sum(AIUsageRecord.co2_kg)).filter(
        AIUsageRecord.project_id == project_id,
        AIUsageRecord.pulled_at >= prev_since,
        AIUsageRecord.pulled_at < since,
    ).scalar() or 0.0

    prev_dev = db.query(func.sum(DeveloperRecord.co2_kg)).filter(
        DeveloperRecord.project_id == project_id,
        DeveloperRecord.uploaded_at >= prev_since,
        DeveloperRecord.uploaded_at < since,
    ).scalar() or 0.0

    prev_total = prev_infra + prev_ai + prev_dev
    trend_pct = ((total - prev_total) / prev_total * 100) if prev_total > 0 else 0.0

    equiv = get_equivalencies(total)

    monthly_summary = MonthlySummary(
        total_co2=round(total, 3),
        infrastructure_co2=round(infra, 3),
        ai_co2=round(ai, 3),
        developer_co2=round(dev, 3),
        trend_pct=round(trend_pct, 1),
        trees_needed=equiv["trees_needed"],
        car_km_equivalent=equiv["car_km_equivalent"],
    )

    # ── Category breakdown ───────────────────────────────────────────────────
    safe_total = total or 1
    category_breakdown = [
        CategoryBreakdown(
            category="Infrastructure",
            co2=round(infra, 3),
            percentage=round((infra / safe_total) * 100, 1),
        ),
        CategoryBreakdown(
            category="AI Usage",
            co2=round(ai, 3),
            percentage=round((ai / safe_total) * 100, 1),
        ),
        CategoryBreakdown(
            category="Developer",
            co2=round(dev, 3),
            percentage=round((dev / safe_total) * 100, 1),
        ),
    ]

    # ── Trend (daily if ≤14 days, else monthly up to 6 months) ──────────────
    monthly_trend = []
    if days <= 14:
        # Daily granularity
        for i in range(days - 1, -1, -1):
            day_dt = now - timedelta(days=i)
            day_str = day_dt.strftime("%Y-%m-%d")
            d_infra = db.query(func.sum(DockerMetricRecord.co2_kg)).filter(
                DockerMetricRecord.project_id == project_id,
                func.strftime("%Y-%m-%d", DockerMetricRecord.collected_at) == day_str,
            ).scalar() or 0.0
            d_ai = db.query(func.sum(AIUsageRecord.co2_kg)).filter(
                AIUsageRecord.project_id == project_id,
                AIUsageRecord.date == day_str,
            ).scalar() or 0.0
            d_dev = db.query(func.sum(DeveloperRecord.co2_kg)).filter(
                DeveloperRecord.project_id == project_id,
                func.strftime("%Y-%m-%d", DeveloperRecord.uploaded_at) == day_str,
            ).scalar() or 0.0
            monthly_trend.append(MonthlyTrend(
                month=day_str,
                infrastructure=round(d_infra, 3),
                ai=round(d_ai, 3),
                developer=round(d_dev, 3),
                total=round(d_infra + d_ai + d_dev, 3),
            ))
    else:
        # Monthly granularity — show up to 6 months back
        months_back = min(6, max(1, (days + 29) // 30))
        for i in range(months_back - 1, -1, -1):
            ref = (now.replace(day=1) - timedelta(days=i * 30)).replace(day=1)
            month_str = ref.strftime("%Y-%m")
            data = get_month_co2(db, proj.id, month_str)
            monthly_trend.append(MonthlyTrend(
                month=month_str,
                infrastructure=round(data["infrastructure"], 3),
                ai=round(data["ai"], 3),
                developer=round(data["developer"], 3),
                total=round(data["total"], 3),
            ))

    # ── Top emission days in range ───────────────────────────────────────────
    daily_rows = db.query(
        func.strftime("%Y-%m-%d", DockerMetricRecord.collected_at).label("day"),
        func.sum(DockerMetricRecord.co2_kg).label("daily_co2"),
    ).filter(
        DockerMetricRecord.project_id == project_id,
        DockerMetricRecord.collected_at >= since,
    ).group_by("day").all()

    ai_daily = db.query(
        AIUsageRecord.date.label("day"),
        func.sum(AIUsageRecord.co2_kg).label("daily_co2"),
    ).filter(
        AIUsageRecord.project_id == project_id,
        AIUsageRecord.pulled_at >= since,
    ).group_by(AIUsageRecord.date).all()

    daily_map: dict[str, float] = {}
    for row in daily_rows:
        daily_map[row.day] = daily_map.get(row.day, 0) + row.daily_co2
    for row in ai_daily:
        daily_map[row.day] = daily_map.get(row.day, 0) + row.daily_co2

    top_days = sorted(daily_map.items(), key=lambda x: x[1], reverse=True)[:7]
    top_emission_days = [TopEmissionDay(date=d, co2=round(v, 4)) for d, v in top_days]

    # ── AI model breakdown in range ──────────────────────────────────────────
    model_rows = db.query(
        AIUsageRecord.model_name,
        func.sum(AIUsageRecord.input_tokens).label("inp"),
        func.sum(AIUsageRecord.output_tokens).label("out"),
        func.sum(AIUsageRecord.co2_kg).label("co2"),
    ).filter(
        AIUsageRecord.project_id == project_id,
        AIUsageRecord.pulled_at >= since,
    ).group_by(AIUsageRecord.model_name).all()

    ai_model_breakdown = [
        AIModelBreakdown(
            model=r.model_name,
            input_tokens=r.inp or 0,
            output_tokens=r.out or 0,
            co2=round(r.co2 or 0, 4),
        )
        for r in model_rows
    ]

    # ── Recent alerts ────────────────────────────────────────────────────────
    alert_rows = db.query(Alert).filter(
        Alert.project_id == project_id
    ).order_by(Alert.triggered_at.desc()).limit(5).all()

    recent_alerts = []
    for a in alert_rows:
        ar = AlertRead.model_validate(a)
        ar.project_name = proj.name
        recent_alerts.append(ar)

    return DashboardData(
        monthly_summary=monthly_summary,
        category_breakdown=category_breakdown,
        monthly_trend=monthly_trend,
        top_emission_days=top_emission_days,
        ai_model_breakdown=ai_model_breakdown,
        recent_alerts=recent_alerts,
    )


@router.post("/projects/{project_id}/refresh")
async def refresh_project(project_id: int, db: Session = Depends(get_db)):
    """Trigger a fresh data pull: poll the server for Docker metrics + pull today's AI usage."""
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")

    results = {"docker_records": 0, "ai_records": 0, "errors": []}

    # Poll server if linked
    if proj.server_id:
        server = db.query(Server).filter(Server.id == proj.server_id).first()
        if server:
            try:
                from services.ssh_collector import collect_docker_metrics
                results["docker_records"] = collect_docker_metrics(db, server)
            except Exception as e:
                results["errors"].append(f"Docker poll failed: {str(e)}")

    # Pull AI usage for recent days
    if proj.ai_provider and proj.ai_provider != "none" and proj.ai_api_key:
        try:
            from services.ai_usage_collector import pull_ai_usage_for_project
            now = datetime.utcnow()
            start_date = (now - timedelta(days=7)).strftime("%Y-%m-%d")
            end_date = now.strftime("%Y-%m-%d")
            results["ai_records"] = await pull_ai_usage_for_project(proj, start_date, end_date, db)
        except Exception as e:
            results["errors"].append(f"AI pull failed: {str(e)}")

    return {
        "message": f"Refreshed: {results['docker_records']} docker records, {results['ai_records']} AI records",
        **results,
    }
