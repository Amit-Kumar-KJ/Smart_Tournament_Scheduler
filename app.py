from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import List, Dict, Any
from scheduler import build_schedule

app = FastAPI(title="Smart Tournament Scheduler")

class GenerateIn(BaseModel):
    teams: List[str] = Field(min_length=2)
    slots: List[str] = Field(min_length=1)
    courts: List[str] = Field(min_length=1)
    min_games_per_team: int = Field(2, ge=1)
    rest_gap_slots: int = Field(0, ge=0)
    time_limit_seconds: int = Field(5, ge=1, le=30)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/generate")
def generate(payload: GenerateIn) -> Dict[str, Any]:
    try:
        schedule, summary = build_schedule(
            teams=payload.teams,
            slots=payload.slots,
            courts=payload.courts,
            min_games_per_team=payload.min_games_per_team,
            rest_gap_slots=payload.rest_gap_slots,
            time_limit_seconds=payload.time_limit_seconds,
        )
        return {"schedule": schedule, "summary": summary}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
