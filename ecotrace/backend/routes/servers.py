from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime

from database import get_db
from models import Server
from schemas import ServerCreate, ServerRead
from services.ssh_collector import test_ssh_connection, collect_docker_metrics, encrypt_key

router = APIRouter()


@router.get("/servers", response_model=List[ServerRead])
def list_servers(db: Session = Depends(get_db)):
    return db.query(Server).order_by(Server.created_at.desc()).all()


@router.post("/servers", response_model=ServerRead)
async def create_server(
    nickname: str = Form(...),
    ssh_host: str = Form(...),
    ssh_port: int = Form(22),
    ssh_username: str = Form("ubuntu"),
    instance_type: str = Form(...),
    cloud_region: str = Form(...),
    cloud_provider: str = Form("AWS"),
    ssh_private_key: Optional[str] = Form(None),
    key_file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
):
    key_text = None
    if key_file:
        content = await key_file.read()
        key_text = content.decode("utf-8")
    elif ssh_private_key:
        key_text = ssh_private_key

    encrypted_key = encrypt_key(key_text) if key_text else None

    server = Server(
        nickname=nickname,
        ssh_host=ssh_host,
        ssh_port=ssh_port,
        ssh_username=ssh_username,
        ssh_private_key_encrypted=encrypted_key,
        instance_type=instance_type,
        cloud_region=cloud_region,
        cloud_provider=cloud_provider,
    )
    db.add(server)
    db.commit()
    db.refresh(server)
    return server


@router.post("/servers/json", response_model=ServerRead)
def create_server_json(data: ServerCreate, db: Session = Depends(get_db)):
    encrypted_key = encrypt_key(data.ssh_private_key) if data.ssh_private_key else None
    server = Server(
        nickname=data.nickname,
        ssh_host=data.ssh_host,
        ssh_port=data.ssh_port,
        ssh_username=data.ssh_username,
        ssh_private_key_encrypted=encrypted_key,
        instance_type=data.instance_type,
        cloud_region=data.cloud_region,
        cloud_provider=data.cloud_provider,
    )
    db.add(server)
    db.commit()
    db.refresh(server)
    return server


@router.put("/servers/{server_id}", response_model=ServerRead)
def update_server(server_id: int, data: ServerCreate, db: Session = Depends(get_db)):
    server = db.query(Server).filter(Server.id == server_id).first()
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")
    server.nickname = data.nickname
    server.ssh_host = data.ssh_host
    server.ssh_port = data.ssh_port
    server.ssh_username = data.ssh_username
    server.instance_type = data.instance_type
    server.cloud_region = data.cloud_region
    server.cloud_provider = data.cloud_provider
    if data.ssh_private_key:
        server.ssh_private_key_encrypted = encrypt_key(data.ssh_private_key)
        server.last_polled_at = None  # reset poll timer when key changes
    db.commit()
    db.refresh(server)
    return server


@router.get("/servers/{server_id}", response_model=ServerRead)
def get_server(server_id: int, db: Session = Depends(get_db)):
    server = db.query(Server).filter(Server.id == server_id).first()
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")
    return server


@router.post("/servers/{server_id}/test-connection")
def test_connection(server_id: int, db: Session = Depends(get_db)):
    server = db.query(Server).filter(Server.id == server_id).first()
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")
    result = test_ssh_connection(server)
    return result


@router.post("/servers/{server_id}/poll")
def poll_server(server_id: int, db: Session = Depends(get_db)):
    server = db.query(Server).filter(Server.id == server_id).first()
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")
    count = collect_docker_metrics(db, server)
    return {"message": f"Collected {count} metric records", "records_created": count}


@router.delete("/servers/{server_id}")
def delete_server(server_id: int, db: Session = Depends(get_db)):
    server = db.query(Server).filter(Server.id == server_id).first()
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")
    db.delete(server)
    db.commit()
    return {"message": "Server deleted"}
