"""
Carbon calculation service using real, published emission factors.
"""
from typing import Optional
import os
import httpx

# ── Instance TDP lookup (Watts) ───────────────────────────────────────────────
INSTANCE_TDP: dict[str, float] = {
    # t2 family
    "t2.nano": 5, "t2.micro": 10, "t2.small": 15, "t2.medium": 25,
    "t2.large": 40, "t2.xlarge": 65, "t2.2xlarge": 80,
    # t3 family
    "t3.nano": 5, "t3.micro": 10, "t3.small": 15, "t3.medium": 25,
    "t3.large": 40, "t3.xlarge": 65, "t3.2xlarge": 80,
    # t3a family
    "t3a.nano": 5, "t3a.micro": 10, "t3a.small": 15, "t3a.medium": 25,
    "t3a.large": 38, "t3a.xlarge": 60, "t3a.2xlarge": 75,
    # c5 family
    "c5.large": 40, "c5.xlarge": 65, "c5.2xlarge": 80,
    "c5.4xlarge": 120, "c5.9xlarge": 200, "c5.18xlarge": 350,
    # c5n family
    "c5n.large": 45, "c5n.xlarge": 70, "c5n.2xlarge": 90,
    "c5n.4xlarge": 130, "c5n.9xlarge": 220, "c5n.18xlarge": 400,
    # m5 family
    "m5.large": 50, "m5.xlarge": 75, "m5.2xlarge": 100,
    "m5.4xlarge": 150, "m5.8xlarge": 250, "m5.12xlarge": 340,
    "m5.16xlarge": 450, "m5.24xlarge": 580,
    # m5a family
    "m5a.large": 48, "m5a.xlarge": 72, "m5a.2xlarge": 95,
    "m5a.4xlarge": 142, "m5a.8xlarge": 240,
    # r5 family
    "r5.large": 55, "r5.xlarge": 80, "r5.2xlarge": 120,
    "r5.4xlarge": 180, "r5.8xlarge": 300, "r5.12xlarge": 420,
    "r5.16xlarge": 520, "r5.24xlarge": 700,
    # c6g (Graviton)
    "c6g.medium": 20, "c6g.large": 35, "c6g.xlarge": 55,
    "c6g.2xlarge": 70, "c6g.4xlarge": 100, "c6g.8xlarge": 170,
    # m6g (Graviton)
    "m6g.medium": 22, "m6g.large": 40, "m6g.xlarge": 60,
    "m6g.2xlarge": 85, "m6g.4xlarge": 130,
    # g4dn (GPU)
    "g4dn.xlarge": 150, "g4dn.2xlarge": 200, "g4dn.4xlarge": 300,
    "g4dn.8xlarge": 450, "g4dn.12xlarge": 600, "g4dn.16xlarge": 700,
}

# ── Regional PUE (Power Usage Effectiveness) ──────────────────────────────────
# Source: AWS published sustainability reports
REGIONAL_PUE: dict[str, float] = {
    "us-east-1": 1.20,
    "us-east-2": 1.20,
    "us-west-1": 1.15,
    "us-west-2": 1.12,
    "ap-south-1": 1.30,     # Mumbai — higher cooling demand
    "ap-southeast-1": 1.20, # Singapore
    "ap-southeast-2": 1.20, # Sydney
    "ap-northeast-1": 1.17, # Tokyo
    "ap-northeast-2": 1.20, # Seoul
    "ap-northeast-3": 1.17, # Osaka
    "eu-west-1": 1.15,      # Ireland
    "eu-west-2": 1.18,      # London
    "eu-west-3": 1.17,      # Paris
    "eu-central-1": 1.16,   # Frankfurt
    "eu-north-1": 1.10,     # Stockholm (very low — Nordic cooling)
    "ca-central-1": 1.15,
    "sa-east-1": 1.20,      # São Paulo
    "me-south-1": 1.25,     # Bahrain
    "af-south-1": 1.22,     # Cape Town
}

# ── Grid carbon intensity by AWS region (kg CO₂ / kWh) ───────────────────────
# Sources: EPA eGRID, IEA, national grid operators
GRID_INTENSITY: dict[str, float] = {
    "us-east-1": 0.415,
    "us-east-2": 0.440,
    "us-west-1": 0.350,
    "us-west-2": 0.150,     # Pacific Northwest hydro
    "ap-south-1": 0.820,    # India — coal-heavy grid
    "ap-southeast-1": 0.490, # Singapore
    "ap-southeast-2": 0.760, # Australia — coal-heavy
    "ap-northeast-1": 0.500, # Japan
    "ap-northeast-2": 0.500, # South Korea
    "ap-northeast-3": 0.500, # Osaka
    "eu-west-1": 0.330,     # Ireland
    "eu-west-2": 0.230,     # UK
    "eu-west-3": 0.056,     # France — nuclear heavy
    "eu-central-1": 0.338,  # Germany
    "eu-north-1": 0.050,    # Sweden — hydro/nuclear
    "ca-central-1": 0.130,  # Canada — hydro heavy
    "sa-east-1": 0.100,     # Brazil — hydro heavy
    "me-south-1": 0.730,    # Bahrain
    "af-south-1": 0.900,    # South Africa — coal
}

# ── AI token emission factors (kg CO₂ per million tokens) ────────────────────
# Output tokens weighted ~3x input because generation is more compute-intensive
AI_TOKEN_FACTORS: dict[str, dict[str, float]] = {
    # OpenAI models
    "gpt-4o": {"input": 0.002, "output": 0.006},
    "gpt-4o-mini": {"input": 0.0005, "output": 0.0015},
    "gpt-4-turbo": {"input": 0.003, "output": 0.009},
    "gpt-4-turbo-preview": {"input": 0.003, "output": 0.009},
    "gpt-4": {"input": 0.003, "output": 0.009},
    "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
    "gpt-3.5-turbo-16k": {"input": 0.0006, "output": 0.0018},
    # Anthropic models
    "claude-3-opus-20240229": {"input": 0.015, "output": 0.045},
    "claude-3-sonnet-20240229": {"input": 0.003, "output": 0.009},
    "claude-3-haiku-20240307": {"input": 0.0003, "output": 0.0009},
    "claude-3-5-sonnet-20241022": {"input": 0.003, "output": 0.009},
    "claude-3-opus": {"input": 0.015, "output": 0.045},
    "claude-3-sonnet": {"input": 0.003, "output": 0.009},
    "claude-3-haiku": {"input": 0.0003, "output": 0.0009},
    # Google models
    "gemini-1.5-pro": {"input": 0.002, "output": 0.006},
    "gemini-1.5-flash": {"input": 0.0004, "output": 0.0012},
    "gemini-pro": {"input": 0.001, "output": 0.003},
    "gemini-ultra": {"input": 0.005, "output": 0.015},
}

# ── Developer device wattage (Watts) ─────────────────────────────────────────
DEVICE_WATTAGE: dict[str, float] = {
    "MacBook Pro": 45.0,
    "MacBook Air": 30.0,
    "Windows Laptop": 65.0,
    "Linux Laptop": 55.0,
    "Desktop": 120.0,
}

# ── Country grid intensity (kg CO₂ / kWh) ────────────────────────────────────
COUNTRY_GRID_INTENSITY: dict[str, float] = {
    "India": 0.820,
    "UK": 0.230,
    "USA": 0.415,
    "Germany": 0.338,
    "Netherlands": 0.390,
    "Singapore": 0.490,
    "Australia": 0.760,
    "Canada": 0.130,
    "France": 0.056,
    "Japan": 0.500,
    "South Korea": 0.500,
    "Brazil": 0.100,
    "Sweden": 0.050,
    "Ireland": 0.330,
    "Portugal": 0.180,
    "Spain": 0.200,
}


def calculate_infrastructure_co2(
    cpu_percent: float,
    instance_type: str,
    region: str,
    duration_hours: float,
) -> float:
    """
    Formula:
    watts = TDP * (cpu_pct / 100)
    energy_kwh = watts * hours * PUE / 1000
    co2_kg = energy_kwh * grid_intensity
    """
    tdp_watts = INSTANCE_TDP.get(instance_type, 40.0)
    pue = REGIONAL_PUE.get(region, 1.20)
    intensity = GRID_INTENSITY.get(region, 0.40)

    watts_used = tdp_watts * (cpu_percent / 100.0)
    energy_kwh = watts_used * duration_hours * pue / 1000.0
    co2_kg = energy_kwh * intensity
    return round(co2_kg, 6)


def calculate_ai_co2(model_name: str, input_tokens: int, output_tokens: int) -> float:
    """
    Calculate CO₂ from AI token usage.
    Output tokens weighted ~3x because generation is more compute-intensive.
    """
    # Try to match model name (case-insensitive partial match)
    factors = None
    model_lower = model_name.lower()
    for key, val in AI_TOKEN_FACTORS.items():
        if key.lower() in model_lower or model_lower in key.lower():
            factors = val
            break

    if factors is None:
        # Default to gpt-3.5-turbo equivalent
        factors = {"input": 0.0005, "output": 0.0015}

    input_co2 = (input_tokens / 1_000_000) * factors["input"]
    output_co2 = (output_tokens / 1_000_000) * factors["output"]
    return round(input_co2 + output_co2, 6)


def calculate_developer_co2(hours: float, device_type: str, country: str) -> float:
    """
    Formula: hours * device_watts / 1000 * grid_intensity
    """
    wattage = DEVICE_WATTAGE.get(device_type, 55.0)
    intensity = COUNTRY_GRID_INTENSITY.get(country, 0.40)
    energy_kwh = (hours * wattage) / 1000.0
    co2_kg = energy_kwh * intensity
    return round(co2_kg, 6)


def get_equivalencies(co2_kg: float) -> dict:
    """
    Convert CO₂ kg into human-relatable equivalencies.
    - Trees: 21.77 kg CO₂ absorbed per tree per year
    - Car km: 0.21 kg CO₂ per km
    """
    trees_needed = co2_kg / 21.77
    car_km_equivalent = co2_kg / 0.21
    return {
        "trees_needed": round(trees_needed, 2),
        "car_km_equivalent": round(car_km_equivalent, 2),
    }


async def try_climatiq(category: str, params: dict) -> Optional[float]:
    """
    Try Climatiq API for accurate emission factors.
    Returns kg CO₂ or None if unavailable/fails.
    """
    api_key = os.getenv("CLIMATIQ_API_KEY")
    if not api_key:
        return None

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                "https://api.climatiq.io/data/v1/estimate",
                headers={"Authorization": f"Bearer {api_key}"},
                json={"emission_factor": {"activity_id": category}, "parameters": params},
            )
            if resp.status_code == 200:
                data = resp.json()
                return data.get("co2e")
    except Exception:
        pass
    return None
