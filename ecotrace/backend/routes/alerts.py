from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List

from database import get_db
from models import Alert, Project
from schemas import AlertRead

router = APIRouter()


@router.get("/alerts", response_model=List[AlertRead])
def list_all_alerts(db: Session = Depends(get_db)):
    """List all alerts globally across all projects."""
    alerts = db.query(Alert).order_by(Alert.triggered_at.desc()).all()
    result = []
    for a in alerts:
        ar = AlertRead.model_validate(a)
        if a.project:
            ar.project_name = a.project.name
        result.append(ar)
    return result


@router.get("/alerts/project/{project_id}", response_model=List[AlertRead])
def list_project_alerts(project_id: int, db: Session = Depends(get_db)):
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    alerts = db.query(Alert).filter(
        Alert.project_id == project_id
    ).order_by(Alert.triggered_at.desc()).all()
    result = []
    for a in alerts:
        ar = AlertRead.model_validate(a)
        ar.project_name = proj.name
        result.append(ar)
    return result


@router.put("/alerts/{alert_id}/read")
def mark_alert_read(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.is_read = True
    db.commit()
    return {"message": "Alert marked as read"}


@router.put("/alerts/read-all")
def mark_all_read(db: Session = Depends(get_db)):
    db.query(Alert).filter(Alert.is_read == False).update({"is_read": True})
    db.commit()
    return {"message": "All alerts marked as read"}
