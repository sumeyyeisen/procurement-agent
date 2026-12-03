from fastapi import FastAPI, HTTPException

from db import run_query
from queries import PRESETS
from report import build_report

app = FastAPI(title="Procurement Agent API")


@app.get("/api/health")
def health():
    return {"status": "ok"}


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


# Statik arayüz: API rotalarından SONRA bağlanmalı
from pathlib import Path
from fastapi.staticfiles import StaticFiles

app.mount(
    "/",
    StaticFiles(directory=Path(__file__).resolve().parent.parent / "frontend", html=True),
    name="frontend",
)
