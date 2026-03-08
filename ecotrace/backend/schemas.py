from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime


# ── Server ────────────────────────────────────────────────────────────────────

class ServerCreate(BaseModel):
    nickname: str
    ssh_host: str
    ssh_port: int = 22
    ssh_username: str = "ubuntu"
    ssh_private_key: Optional[str] = None  # plain key; stored encrypted
    instance_type: str
    cloud_region: str
    cloud_provider: str = "AWS"


class ServerRead(BaseModel):
    id: int
    nickname: str
    ssh_host: str
    ssh_port: int
    ssh_username: str
    instance_type: str
    cloud_region: str
    cloud_provider: str
    created_at: datetime
    last_polled_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


# ── Project ───────────────────────────────────────────────────────────────────

class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None
    project_type: str = "fullstack"
    server_id: Optional[int] = None
    container_names: Optional[str] = None
    ai_provider: Optional[str] = "none"
    ai_api_key: Optional[str] = None


class ProjectRead(BaseModel):
    id: int
    name: str
    slug: str
    description: Optional[str] = None
    project_type: str
    server_id: Optional[int] = None
    container_names: Optional[str] = None
    ai_provider: Optional[str] = None
    created_at: datetime
    monthly_co2: Optional[float] = 0.0
    trend_pct: Optional[float] = 0.0
    unread_alerts: Optional[int] = 0

    model_config = {"from_attributes": True}


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    project_type: Optional[str] = None
    server_id: Optional[int] = None
    container_names: Optional[str] = None
    ai_provider: Optional[str] = None
    ai_api_key: Optional[str] = None


# ── Project Onboarding (multi-step wizard) ────────────────────────────────────

class OnboardServerConfig(BaseModel):
    """Inline server creation during project onboarding (Step 2)."""
    nickname: str
    ssh_host: str
    ssh_port: int = 22
    ssh_username: str = "ubuntu"
    ssh_private_key: Optional[str] = None
    instance_type: str = "t3.medium"
    cloud_region: str = "ap-south-1"
    cloud_provider: str = "AWS"
    container_names: Optional[str] = None  # comma-separated


class ProjectOnboardCreate(BaseModel):
    """Full onboarding payload — creates server + project in one request."""
    # Step 1: Basics
    name: str
    description: Optional[str] = None
    project_type: str = "fullstack"
    # Step 2: Server (optional — skip if no infrastructure monitoring)
    server: Optional[OnboardServerConfig] = None
    # Step 3: AI
    ai_provider: Optional[str] = "none"
    ai_api_key: Optional[str] = None       # Stored encrypted; used for live usage pulls
    pull_last_30_days: bool = False        # Trigger immediate AI usage backfill


# ── Records ───────────────────────────────────────────────────────────────────

class DockerMetricRead(BaseModel):
    id: int
    project_id: int
    collected_at: datetime
    container_name: str
    cpu_percent: float
    memory_mb: float
    network_io_mb: float
    duration_hours: float
    co2_kg: float

    model_config = {"from_attributes": True}


class AIUsageRead(BaseModel):
    id: int
    project_id: int
    date: str
    model_name: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    co2_kg: float
    pulled_at: datetime

    model_config = {"from_attributes": True}


class DeveloperRecordRead(BaseModel):
    id: int
    project_id: int
    employee_name: str
    role: Optional[str] = None
    location: Optional[str] = None
    device_type: Optional[str] = None
    hours_allocated: float
    month_year: str
    co2_kg: float
    uploaded_at: datetime

    model_config = {"from_attributes": True}


# ── Alerts ────────────────────────────────────────────────────────────────────

class AlertRead(BaseModel):
    id: int
    project_id: int
    alert_type: str
    message: str
    threshold_value: Optional[float] = None
    actual_value: Optional[float] = None
    triggered_at: datetime
    is_read: bool
    severity: str
    project_name: Optional[str] = None

    model_config = {"from_attributes": True}


# ── Dashboard ─────────────────────────────────────────────────────────────────

class MonthlySummary(BaseModel):
    total_co2: float
    infrastructure_co2: float
    ai_co2: float
    developer_co2: float
    trend_pct: float
    trees_needed: float
    car_km_equivalent: float


class CategoryBreakdown(BaseModel):
    category: str
    co2: float
    percentage: float


class MonthlyTrend(BaseModel):
    month: str
    infrastructure: float
    ai: float
    developer: float
    total: float


class TopEmissionDay(BaseModel):
    date: str
    co2: float


class AIModelBreakdown(BaseModel):
    model: str
    input_tokens: int
    output_tokens: int
    co2: float


class DashboardData(BaseModel):
    monthly_summary: MonthlySummary
    category_breakdown: List[CategoryBreakdown]
    monthly_trend: List[MonthlyTrend]
    top_emission_days: List[TopEmissionDay]
    ai_model_breakdown: List[AIModelBreakdown]
    recent_alerts: List[AlertRead]


# ── Chat ──────────────────────────────────────────────────────────────────────

class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    project_id: Optional[int] = None
    message: str
    history: List[ChatMessage] = []


# ── Usage Pull ────────────────────────────────────────────────────────────────

class AIPullRequest(BaseModel):
    project_id: int
    start_date: str
    end_date: str
