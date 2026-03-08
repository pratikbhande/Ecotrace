import json
import os
import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from database import get_db
from models import Project
from schemas import ChatRequest

logger = logging.getLogger(__name__)
router = APIRouter()


def build_system_prompt(project, dashboard_data: dict) -> str:
    ms = dashboard_data.get("monthly_summary", {})
    return f"""You are EcoTrace AI, a carbon intelligence assistant for the {project.name} project.

CURRENT PROJECT DATA (this month):
- Total CO₂: {ms.get('total_co2', 0):.3f} kg
- Infrastructure CO₂: {ms.get('infrastructure_co2', 0):.3f} kg
- AI Usage CO₂: {ms.get('ai_co2', 0):.3f} kg
- Developer CO₂: {ms.get('developer_co2', 0):.3f} kg
- Month-over-month trend: {ms.get('trend_pct', 0):+.1f}%
- Trees needed to offset: {ms.get('trees_needed', 0):.1f}
- Equivalent car km: {ms.get('car_km_equivalent', 0):.1f} km

CATEGORY BREAKDOWN:
{json.dumps(dashboard_data.get('category_breakdown', []), indent=2)}

AI MODEL BREAKDOWN:
{json.dumps(dashboard_data.get('ai_model_breakdown', []), indent=2)}

TOP EMISSION DAYS:
{json.dumps(dashboard_data.get('top_emission_days', [])[:5], indent=2)}

INSTRUCTIONS:
- Be specific and data-driven — always reference actual numbers from the project data above
- Provide actionable recommendations when asked
- Be concise but informative
- Use metric values in your responses (kg CO₂, kWh, etc.)
- When asked about reduction strategies, be specific about expected impact
- You are an expert in cloud infrastructure, AI compute costs, and sustainable software engineering
"""


@router.post("/chat")
async def chat_endpoint(request: ChatRequest, db: Session = Depends(get_db)):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key.startswith("sk-placeholder"):
        async def mock_stream():
            response = "I'm EcoTrace AI. To enable full AI chat, please configure your OPENAI_API_KEY in the backend environment. In the meantime, I can tell you that based on your dashboard data, the main emissions sources are infrastructure, AI usage, and developer activity."
            for word in response.split():
                yield f"data: {json.dumps({'content': word + ' '})}\n\n"
            yield "data: [DONE]\n\n"
        return StreamingResponse(mock_stream(), media_type="text/event-stream")

    # Get project context
    project = None
    dashboard_data = {}
    if request.project_id:
        project = db.query(Project).filter(Project.id == request.project_id).first()
        if project:
            from routes.projects import get_dashboard
            try:
                dashboard_obj = get_dashboard(request.project_id, db)
                dashboard_data = dashboard_obj.model_dump()
            except Exception as e:
                logger.warning(f"Could not fetch dashboard for chat context: {e}")

    system_prompt = build_system_prompt(project, dashboard_data) if project else (
        "You are EcoTrace AI, a carbon footprint intelligence assistant. Help users understand and reduce their software carbon emissions."
    )

    try:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=api_key)

        messages = [{"role": "system", "content": system_prompt}]
        for msg in request.history[-10:]:
            messages.append({"role": msg.role, "content": msg.content})
        messages.append({"role": "user", "content": request.message})

        async def generate():
            try:
                # Use create(stream=True) — compatible with openai>=1.0.0
                stream = await client.chat.completions.create(
                    model="gpt-4o",
                    messages=messages,
                    max_tokens=1000,
                    stream=True,
                )
                async for chunk in stream:
                    if chunk.choices and chunk.choices[0].delta.content:
                        content = chunk.choices[0].delta.content
                        yield f"data: {json.dumps({'content': content})}\n\n"
            except Exception as e:
                logger.error(f"OpenAI streaming error: {e}")
                yield f"data: {json.dumps({'content': f'Error: {str(e)}'})}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(generate(), media_type="text/event-stream")

    except Exception as e:
        logger.error(f"Chat endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
