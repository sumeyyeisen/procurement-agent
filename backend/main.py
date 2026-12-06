from fastapi import FastAPI, HTTPException

from db import run_query
from queries import PRESETS
from report import build_report
from agent import agent_available, ask_agent
from pydantic import BaseModel, Field

app = FastAPI(title="Procurement Agent API")


@app.get("/api/health")
def health():
    return {"status": "ok", "agent": agent_available()}


@app.get("/api/presets")
def list_presets():
    return [
        {"id": key, "title": p["title"], "description": p["description"]}
        for key, p in PRESETS.items()
    ]


@app.get("/api/presets/{preset_id}")
def run_preset(preset_id: str):
    preset = PRESETS.get(preset_id)
    if preset is None:
        raise HTTPException(status_code=404, detail="Böyle bir hazır soru yok.")
    result = run_query(preset["sql"])
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return {"title": preset["title"], **result}


@app.get("/api/report")
def weekly_report():
    try:
        return build_report()
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc))


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@app.post("/api/ask")
def ask(body: AskRequest):
    if not agent_available():
        raise HTTPException(status_code=503, detail="Claude API anahtarı tanımlı değil.")
    try:
        return ask_agent(body.question)
    except Exception as exc:  # ağ hatası, kota vb.: ayrıntıyı istemciye sızdırma
        raise HTTPException(status_code=502, detail=f"Agent hatası: {type(exc).__name__}")


# Statik arayüz: API rotalarından SONRA bağlanmalı
from pathlib import Path
from fastapi.staticfiles import StaticFiles

app.mount(
    "/",
    StaticFiles(directory=Path(__file__).resolve().parent.parent / "frontend", html=True),
    name="frontend",
)
