import io
import asyncio
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from database import get_db
from models import Project, DeveloperRecord, AIUsageRecord, DockerMetricRecord
from schemas import AIPullRequest, DeveloperRecordRead, DockerMetricRead, AIUsageRead
from services.carbon_calculator import calculate_developer_co2
from services.ai_usage_collector import pull_ai_usage_for_project

router = APIRouter()


@router.post("/usage/ai/pull")
async def pull_ai_usage(data: AIPullRequest, db: Session = Depends(get_db)):
    proj = db.query(Project).filter(Project.id == data.project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")

    count = await pull_ai_usage_for_project(proj, data.start_date, data.end_date, db)
    return {"message": f"Pulled {count} records", "records_created": count}


@router.post("/usage/developer/upload")
async def upload_developer_csv(
    project_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")

    try:
        import pandas as pd
        content = await file.read()
        df = pd.read_csv(io.BytesIO(content))

        # Normalize column names (flexible parsing)
        df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

        # Map common column name variations
        col_map = {
            "name": ["name", "employee_name", "employee", "emp_name", "full_name"],
            "role": ["role", "position", "job_title", "title"],
            "location": ["location", "country", "country_location"],
            "device_type": ["device_type", "device", "laptop_type", "computer"],
            "hours": ["hours", "hours_allocated", "hours_worked", "allocated_hours"],
            "month_year": ["month_year", "month", "period", "billing_month"],
        }

        def find_col(df, options):
            for opt in options:
                if opt in df.columns:
                    return opt
            return None

        name_col = find_col(df, col_map["name"])
        role_col = find_col(df, col_map["role"])
        loc_col = find_col(df, col_map["location"])
        device_col = find_col(df, col_map["device_type"])
        hours_col = find_col(df, col_map["hours"])
        month_col = find_col(df, col_map["month_year"])

        if not name_col or not hours_col:
            raise HTTPException(
                status_code=400,
                detail="CSV must have at minimum 'name' (or 'employee_name') and 'hours' (or 'hours_allocated') columns"
            )

        records_created = 0
        now = datetime.utcnow()
        month_str = now.strftime("%Y-%m")

        for _, row in df.iterrows():
            employee_name = str(row[name_col]).strip()
            if not employee_name or employee_name == "nan":
                continue

            role = str(row[role_col]).strip() if role_col and str(row[role_col]) != "nan" else None
            location = str(row[loc_col]).strip() if loc_col and str(row[loc_col]) != "nan" else "India"
            device_type = str(row[device_col]).strip() if device_col and str(row[device_col]) != "nan" else "MacBook Pro"
            hours = float(row[hours_col]) if hours_col else 0.0
            row_month = str(row[month_col]).strip() if month_col and str(row[month_col]) != "nan" else month_str

            co2 = calculate_developer_co2(hours, device_type, location)

            record = DeveloperRecord(
                project_id=proj.id,
                employee_name=employee_name,
                role=role,
                location=location,
                device_type=device_type,
                hours_allocated=hours,
                month_year=row_month,
                co2_kg=co2,
                uploaded_at=now,
            )
            db.add(record)
            records_created += 1

        db.commit()
        return {"message": f"Uploaded {records_created} developer records", "records_created": records_created}

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"CSV parsing error: {str(e)}")


@router.get("/usage/developer/history", response_model=List[DeveloperRecordRead])
def developer_history(project_id: int = None, db: Session = Depends(get_db)):
    q = db.query(DeveloperRecord)
    if project_id:
        q = q.filter(DeveloperRecord.project_id == project_id)
    return q.order_by(DeveloperRecord.uploaded_at.desc()).limit(100).all()


@router.get("/usage/docker/history", response_model=List[DockerMetricRead])
def docker_history(project_id: int = None, db: Session = Depends(get_db)):
    q = db.query(DockerMetricRecord)
    if project_id:
        q = q.filter(DockerMetricRecord.project_id == project_id)
    return q.order_by(DockerMetricRecord.collected_at.desc()).limit(20).all()
