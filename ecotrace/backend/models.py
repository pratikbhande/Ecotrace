from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


class Server(Base):
    __tablename__ = "servers"

    id = Column(Integer, primary_key=True, index=True)
    nickname = Column(String, nullable=False)
    ssh_host = Column(String, nullable=False)
    ssh_port = Column(Integer, default=22)
    ssh_username = Column(String, default="ubuntu")
    ssh_private_key_encrypted = Column(Text, nullable=True)
    ssh_passphrase_encrypted = Column(Text, nullable=True)  # key passphrase, stored encrypted
    instance_type = Column(String, nullable=False)
    cloud_region = Column(String, nullable=False)
    cloud_provider = Column(String, nullable=False, default="AWS")
    created_at = Column(DateTime, default=datetime.utcnow)
    last_polled_at = Column(DateTime, nullable=True)

    projects = relationship("Project", back_populates="server")


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    slug = Column(String, unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    project_type = Column(String, nullable=False, default="fullstack")
    server_id = Column(Integer, ForeignKey("servers.id"), nullable=True)
    container_names = Column(String, nullable=True)  # comma-separated
    ai_provider = Column(String, nullable=True, default="none")
    ai_api_key = Column(Text, nullable=True)  # stored encrypted
    created_at = Column(DateTime, default=datetime.utcnow)

    server = relationship("Server", back_populates="projects")
    docker_metrics = relationship("DockerMetricRecord", back_populates="project", cascade="all, delete-orphan")
    ai_usage = relationship("AIUsageRecord", back_populates="project", cascade="all, delete-orphan")
    developer_records = relationship("DeveloperRecord", back_populates="project", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="project", cascade="all, delete-orphan")


class DockerMetricRecord(Base):
    __tablename__ = "docker_metric_records"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    collected_at = Column(DateTime, default=datetime.utcnow)
    container_name = Column(String, nullable=False)
    cpu_percent = Column(Float, default=0.0)
    memory_mb = Column(Float, default=0.0)
    network_io_mb = Column(Float, default=0.0)
    duration_hours = Column(Float, default=6.0)
    co2_kg = Column(Float, default=0.0)

    project = relationship("Project", back_populates="docker_metrics")


class AIUsageRecord(Base):
    __tablename__ = "ai_usage_records"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    date = Column(String, nullable=False)  # YYYY-MM-DD
    model_name = Column(String, nullable=False)
    input_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    co2_kg = Column(Float, default=0.0)
    pulled_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="ai_usage")


class DeveloperRecord(Base):
    __tablename__ = "developer_records"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    employee_name = Column(String, nullable=False)
    role = Column(String, nullable=True)
    location = Column(String, nullable=True)
    device_type = Column(String, nullable=True)
    hours_allocated = Column(Float, default=0.0)
    month_year = Column(String, nullable=False)  # "2024-01"
    co2_kg = Column(Float, default=0.0)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="developer_records")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    alert_type = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    threshold_value = Column(Float, nullable=True)
    actual_value = Column(Float, nullable=True)
    triggered_at = Column(DateTime, default=datetime.utcnow)
    is_read = Column(Boolean, default=False)
    severity = Column(String, default="info")  # critical / warning / info

    project = relationship("Project", back_populates="alerts")
