"""Large practice tasks on maintaining accounts: generated with fresh numbers, checked cell by cell."""
import random

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .. import predictions
from ..db import get_db
from ..models import ProgressEvent, User
from ..security import learner
from ..services import gamification as gm
from ..services import tasks

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


class TaskRef(BaseModel):
    kind: str
    seed: int | None = Field(default=None, ge=0, le=10**9)


class CheckIn(TaskRef):
    seed: int = Field(ge=0, le=10**9)
    answers: dict[str, dict[str, str]] = {}


def _task(kind: str, seed: int) -> tasks.Task:
    if kind not in tasks.GENERATORS:
        raise HTTPException(404, "Unknown task")
    return tasks.make(kind, seed)


@router.get("")
def catalog(user: User = Depends(learner)):
    """The tasks, with how likely the topic each one practises is to be examined (from the past-paper forecast)."""
    forecast = {t["topic"]: t for t in predictions.load_meta()["subjects"]["accounting"]["topics"]}
    out = []
    for kind, gen in tasks.GENERATORS.items():
        sample = gen(random.Random(f"{kind}:0"))
        topic = tasks.FORECAST_TOPIC.get(kind)
        f = forecast.get(topic or "")
        out.append({"kind": kind, "level": sample.level, "title": sample.title, "marks": sum(p.marks for p in sample.parts),
                    "parts": len(sample.parts), "topic": topic, "band": f["band"] if f else None,
                    "likelihood": f["paper2_likelihood"] if f else None})
    return sorted(out, key=lambda x: (x["level"] != "AL", -(x["likelihood"] or 0)))


@router.post("/new")
def new_task(body: TaskRef, user: User = Depends(learner)):
    seed = body.seed if body.seed is not None else random.randrange(10**9)
    return {"seed": seed, "task": tasks.public(_task(body.kind, seed))}


@router.post("/check")
def check_task(body: CheckIn, user: User = Depends(learner), db: Session = Depends(get_db)):
    task = _task(body.kind, body.seed)
    res = tasks.check(task, body.answers)
    if res["all_correct"]:
        db.add(ProgressEvent(user_id=user.id, event_type="task_completed", score=100.0))
        gm.touch_streak(db, user.id)
        db.commit()
    return res


@router.post("/reveal")
def reveal(body: CheckIn, user: User = Depends(learner)):
    return tasks.solution(_task(body.kind, body.seed))
