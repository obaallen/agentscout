import hashlib
import hmac
import time

from fastapi import BackgroundTasks, FastAPI, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy import text

from .config import settings
from .db import SessionLocal
from .graph import run_pipeline
from .models import Run, RunStatus

app = FastAPI(title="AgentScout Worker", version="0.1.0")


class TriggerBody(BaseModel):
    runId: str


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/db")
def health_db() -> dict[str, str]:
    with SessionLocal() as db:
        db.execute(text("SELECT 1"))
    return {"status": "ok"}


def _execute(run_id: str) -> None:
    run_pipeline(run_id)


@app.post("/runs/trigger")
def trigger_run(
    body: TriggerBody,
    background_tasks: BackgroundTasks,
    x_worker_timestamp: str | None = Header(default=None),
    x_worker_signature: str | None = Header(default=None),
) -> dict[str, str]:
    if not x_worker_timestamp or not x_worker_signature:
        raise HTTPException(status_code=401, detail="Unauthorized")

    payload = body.model_dump_json()
    expected = hmac.new(
        settings.worker_shared_secret.encode("utf-8"),
        f"{x_worker_timestamp}.{payload}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(expected, x_worker_signature):
        raise HTTPException(status_code=401, detail="Invalid signature")

    if abs(time.time() * 1000 - int(x_worker_timestamp)) > 5 * 60 * 1000:
        raise HTTPException(status_code=401, detail="Signature expired")

    with SessionLocal() as db:
        run = db.get(Run, body.runId)
        if not run:
            raise HTTPException(status_code=404, detail="Run not found")
        if run.status in {RunStatus.RUNNING, RunStatus.COMPLETED}:
            return {"status": "ignored", "runId": body.runId}

    background_tasks.add_task(_execute, body.runId)
    return {"status": "accepted", "runId": body.runId}
