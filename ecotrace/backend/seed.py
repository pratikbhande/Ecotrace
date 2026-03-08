"""
Seed the database with realistic demo data for RFP Portal project.
Only runs if the database is empty.
"""
import random
from datetime import datetime, timedelta

from database import SessionLocal
from models import Alert, AIUsageRecord, DeveloperRecord, DockerMetricRecord, Project, Server
from services.carbon_calculator import (
    calculate_ai_co2,
    calculate_developer_co2,
    calculate_infrastructure_co2,
)


def seed_database():
    # Seeding disabled — projects are onboarded via the wizard with real data
    return
    db = SessionLocal()
    try:
        # Only seed if empty
        if db.query(Server).count() > 0:
            return

        print("Seeding database with demo data...")

        # ── Seed Server ────────────────────────────────────────────────────────
        server = Server(
            nickname="AWS Mumbai (Production)",
            ssh_host="ec2-13-126-42-100.ap-south-1.compute.amazonaws.com",
            ssh_port=22,
            ssh_username="ubuntu",
            ssh_private_key_encrypted=None,  # No real key for demo
            instance_type="t3.medium",
            cloud_region="ap-south-1",
            cloud_provider="AWS",
        )
        db.add(server)
        db.flush()

        # ── Seed Project ───────────────────────────────────────────────────────
        project = Project(
            name="RFP Portal",
            slug="RFP_PORTAL",
            description="AI-powered RFP response generation and management platform",
            project_type="fullstack",
            server_id=server.id,
            container_names="rfp-api,rfp-frontend",
            ai_provider="openai",
        )
        db.add(project)
        db.flush()

        now = datetime.utcnow()
        rng = random.Random(42)  # Fixed seed for reproducibility

        # ── Seed 6 months of Docker Metrics ───────────────────────────────────
        # Every 6 hours for 2 containers over 6 months
        containers = ["rfp-api", "rfp-frontend"]
        for month_offset in range(5, -1, -1):
            ref_date = now.replace(day=1) - timedelta(days=month_offset * 30)
            days_in_month = 28

            for day in range(days_in_month):
                for hour_slot in range(0, 24, 6):
                    timestamp = ref_date + timedelta(days=day, hours=hour_slot)
                    if timestamp > now:
                        break

                    for container in containers:
                        # Realistic CPU variation 15-45%, weekday vs weekend pattern
                        weekday = timestamp.weekday()
                        base_cpu = 30.0 if weekday < 5 else 18.0
                        cpu_percent = base_cpu + rng.uniform(-10, 12)
                        cpu_percent = max(5.0, min(60.0, cpu_percent))

                        # Slight upward trend over months
                        trend_factor = 1.0 + (month_offset * 0.03)
                        cpu_percent = min(70.0, cpu_percent * (1 / trend_factor))

                        co2 = calculate_infrastructure_co2(
                            cpu_percent=cpu_percent,
                            instance_type="t3.medium",
                            region="ap-south-1",
                            duration_hours=6.0,
                        )

                        record = DockerMetricRecord(
                            project_id=project.id,
                            collected_at=timestamp,
                            container_name=container,
                            cpu_percent=round(cpu_percent, 2),
                            memory_mb=round(rng.uniform(256, 512), 1),
                            network_io_mb=round(rng.uniform(10, 80), 2),
                            duration_hours=6.0,
                            co2_kg=co2,
                        )
                        db.add(record)

        # ── Seed 6 months of AI Usage Records ─────────────────────────────────
        # Mix of gpt-4o and gpt-3.5-turbo with upward trend
        models_config = [
            ("gpt-4o", 0.4),
            ("gpt-3.5-turbo", 0.6),
        ]

        for month_offset in range(5, -1, -1):
            ref_date = now.replace(day=1) - timedelta(days=month_offset * 30)
            days_in_month = 28
            # Upward trend: more tokens each month
            base_multiplier = 0.6 + (5 - month_offset) * 0.1

            for day in range(days_in_month):
                date_obj = ref_date + timedelta(days=day)
                if date_obj > now:
                    break

                date_str = date_obj.strftime("%Y-%m-%d")

                # Skip some days (weekends have less activity)
                if date_obj.weekday() >= 5 and rng.random() > 0.3:
                    continue

                for model_name, ratio in models_config:
                    if rng.random() > 0.7:
                        continue  # Not every model used every day

                    # gpt-4o gets fewer tokens (expensive), gpt-3.5 gets more
                    if model_name == "gpt-4o":
                        inp = int(rng.uniform(50000, 200000) * base_multiplier)
                        out = int(rng.uniform(15000, 60000) * base_multiplier)
                    else:
                        inp = int(rng.uniform(100000, 400000) * base_multiplier)
                        out = int(rng.uniform(30000, 120000) * base_multiplier)

                    co2 = calculate_ai_co2(model_name, inp, out)

                    record = AIUsageRecord(
                        project_id=project.id,
                        date=date_str,
                        model_name=model_name,
                        input_tokens=inp,
                        output_tokens=out,
                        total_tokens=inp + out,
                        co2_kg=co2,
                        pulled_at=date_obj + timedelta(hours=1),
                    )
                    db.add(record)

        # ── Seed 3 months of Developer Records ────────────────────────────────
        developers = [
            {"name": "Priya Sharma", "role": "Full Stack Developer", "location": "India", "device": "MacBook Pro"},
            {"name": "Arjun Mehta", "role": "Backend Engineer", "location": "India", "device": "MacBook Pro"},
            {"name": "Sneha Patel", "role": "Frontend Developer", "location": "India", "device": "MacBook Air"},
        ]

        for month_offset in range(2, -1, -1):
            ref_date = now.replace(day=1) - timedelta(days=month_offset * 30)
            month_str = ref_date.strftime("%Y-%m")

            for dev in developers:
                hours = rng.uniform(140, 180)  # ~160 hours/month
                co2 = calculate_developer_co2(hours, dev["device"], dev["location"])

                record = DeveloperRecord(
                    project_id=project.id,
                    employee_name=dev["name"],
                    role=dev["role"],
                    location=dev["location"],
                    device_type=dev["device"],
                    hours_allocated=round(hours, 1),
                    month_year=month_str,
                    co2_kg=co2,
                    uploaded_at=ref_date + timedelta(days=3),
                )
                db.add(record)

        # ── Seed Alerts ────────────────────────────────────────────────────────
        alert1 = Alert(
            project_id=project.id,
            alert_type="total_critical",
            message="Critical: Total monthly emissions exceeded 50 kg CO₂ (54.3 kg). Immediate review recommended.",
            threshold_value=50.0,
            actual_value=54.3,
            triggered_at=now - timedelta(days=2),
            is_read=False,
            severity="critical",
        )
        alert2 = Alert(
            project_id=project.id,
            alert_type="daily_spike",
            message="Emission spike detected: 2.4x above daily average. Possible batch AI job or infrastructure issue.",
            threshold_value=1.5,
            actual_value=3.6,
            triggered_at=now - timedelta(days=5),
            is_read=False,
            severity="warning",
        )
        db.add(alert1)
        db.add(alert2)

        db.commit()
        print("Database seeded successfully.")
        print(f"  Server: {server.nickname}")
        print(f"  Project: {project.name} (slug: {project.slug})")

    except Exception as e:
        print(f"Seeding error: {e}")
        db.rollback()
        raise
    finally:
        db.close()
