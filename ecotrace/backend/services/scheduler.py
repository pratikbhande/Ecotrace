"""
APScheduler setup for background jobs:
- Docker metrics: every 6 hours
- AI usage pull: daily at 2am
- Alert checks: daily at 6am
"""
import logging
from datetime import datetime, timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()


def collect_docker_metrics_job():
    """Job: SSH into all servers and collect Docker stats."""
    from database import SessionLocal
    from services.ssh_collector import collect_all_servers
    db = SessionLocal()
    try:
        collect_all_servers(db)
    except Exception as e:
        logger.error(f"Docker metrics job failed: {e}")
    finally:
        db.close()


def pull_ai_usage_job():
    """Job: Pull AI usage for all projects (yesterday's data)."""
    import asyncio
    from database import SessionLocal
    from models import Project
    from services.ai_usage_collector import pull_ai_usage_for_project

    db = SessionLocal()
    try:
        yesterday = (datetime.utcnow() - timedelta(days=1)).strftime("%Y-%m-%d")
        projects = db.query(Project).all()
        for project in projects:
            if project.ai_provider and project.ai_provider != "none":
                try:
                    asyncio.run(pull_ai_usage_for_project(project, yesterday, yesterday, db))
                except Exception as e:
                    logger.error(f"AI usage pull failed for {project.slug}: {e}")
    finally:
        db.close()


def check_alerts_job():
    """Job: Check thresholds and create alerts if needed."""
    from database import SessionLocal
    from models import Project, Alert
    from sqlalchemy import func

    db = SessionLocal()
    try:
        now = datetime.utcnow()
        current_month = now.strftime("%Y-%m")
        last_month = (now.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
        projects = db.query(Project).all()

        for project in projects:
            _check_project_alerts(db, project, current_month, last_month)
        db.commit()
    except Exception as e:
        logger.error(f"Alert check job failed: {e}")
        db.rollback()
    finally:
        db.close()


def _check_project_alerts(db, project, current_month: str, last_month: str):
    from models import DockerMetricRecord, AIUsageRecord, DeveloperRecord, Alert
    from sqlalchemy import func

    def month_filter(model, date_col, month_str):
        return db.query(func.sum(model.co2_kg)).filter(
            model.project_id == project.id,
            func.strftime("%Y-%m", date_col) == month_str,
        ).scalar() or 0.0

    # Current month totals
    infra_co2 = month_filter(DockerMetricRecord, DockerMetricRecord.collected_at, current_month)
    ai_co2 = month_filter(AIUsageRecord, AIUsageRecord.pulled_at, current_month)
    dev_co2 = month_filter(DeveloperRecord, DeveloperRecord.uploaded_at, current_month)
    total_co2 = infra_co2 + ai_co2 + dev_co2

    # Last month totals
    infra_co2_last = month_filter(DockerMetricRecord, DockerMetricRecord.collected_at, last_month)
    ai_co2_last = month_filter(AIUsageRecord, AIUsageRecord.pulled_at, last_month)
    dev_co2_last = month_filter(DeveloperRecord, DeveloperRecord.uploaded_at, last_month)
    total_co2_last = infra_co2_last + ai_co2_last + dev_co2_last

    def alert_exists(alert_type: str) -> bool:
        existing = db.query(Alert).filter(
            Alert.project_id == project.id,
            Alert.alert_type == alert_type,
            func.strftime("%Y-%m", Alert.triggered_at) == current_month,
        ).first()
        return existing is not None

    def create_alert(alert_type: str, message: str, threshold: float, actual: float, severity: str):
        if not alert_exists(alert_type):
            alert = Alert(
                project_id=project.id,
                alert_type=alert_type,
                message=message,
                threshold_value=threshold,
                actual_value=actual,
                severity=severity,
                triggered_at=datetime.utcnow(),
                is_read=False,
            )
            db.add(alert)

    # Warning: monthly AI CO2 > 10 kg
    if ai_co2 > 10:
        create_alert("ai_threshold", f"AI emissions exceeded 10 kg CO₂ this month ({ai_co2:.2f} kg)", 10, ai_co2, "warning")

    # Warning: monthly total > 25 kg
    if total_co2 > 25:
        create_alert("total_warning", f"Total monthly emissions exceeded 25 kg CO₂ ({total_co2:.2f} kg)", 25, total_co2, "warning")

    # Critical: monthly total > 50 kg
    if total_co2 > 50:
        create_alert("total_critical", f"Critical: Total monthly emissions exceeded 50 kg CO₂ ({total_co2:.2f} kg)", 50, total_co2, "critical")

    # Month-over-month trend alerts
    if total_co2_last > 0:
        change_pct = ((total_co2 - total_co2_last) / total_co2_last) * 100
        if change_pct > 50:
            create_alert("mom_critical", f"Critical: Emissions increased {change_pct:.1f}% vs last month", 50, change_pct, "critical")
        elif change_pct > 25:
            create_alert("mom_warning", f"Emissions increased {change_pct:.1f}% vs last month", 25, change_pct, "warning")

    # Daily spike detection
    from models import DockerMetricRecord
    daily_records = db.query(
        func.strftime("%Y-%m-%d", DockerMetricRecord.collected_at).label("day"),
        func.sum(DockerMetricRecord.co2_kg).label("daily_co2"),
    ).filter(
        DockerMetricRecord.project_id == project.id,
        func.strftime("%Y-%m", DockerMetricRecord.collected_at) == current_month,
    ).group_by("day").all()

    if len(daily_records) > 1:
        daily_values = [r.daily_co2 for r in daily_records]
        avg_daily = sum(daily_values) / len(daily_values)
        max_daily = max(daily_values)
        if avg_daily > 0 and max_daily > avg_daily * 3:
            create_alert("daily_spike", f"Daily spike detected: {max_daily:.3f} kg CO₂ (avg {avg_daily:.3f} kg)", avg_daily * 3, max_daily, "info")


def start_scheduler():
    """Start the APScheduler background scheduler."""
    if not scheduler.running:
        # Docker metrics every 6 hours
        scheduler.add_job(
            collect_docker_metrics_job,
            trigger=IntervalTrigger(hours=6),
            id="docker_metrics",
            replace_existing=True,
            misfire_grace_time=300,
        )
        # AI usage daily at 2am UTC
        scheduler.add_job(
            pull_ai_usage_job,
            trigger=CronTrigger(hour=2, minute=0),
            id="ai_usage",
            replace_existing=True,
        )
        # Alert checks daily at 6am UTC
        scheduler.add_job(
            check_alerts_job,
            trigger=CronTrigger(hour=6, minute=0),
            id="alert_checks",
            replace_existing=True,
        )
        scheduler.start()
        logger.info("Scheduler started with 3 jobs: docker_metrics, ai_usage, alert_checks")
