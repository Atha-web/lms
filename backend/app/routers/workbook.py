"""Digital Accounting Workbook API. Stateless and deterministic: the client sends its working and gets
validation, hints and computed statements back. Completing a balanced trial balance awards a badge."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import ProgressEvent, User
from ..security import current_user
from ..services import accounting as acc
from ..services import gamification as gm

router = APIRouter(prefix="/api/workbook", tags=["workbook"])


class Line(BaseModel):
    account: str
    debit: float = Field(0, ge=0)
    credit: float = Field(0, ge=0)


class Entry(BaseModel):
    date: str | None = None
    narration: str = ""
    lines: list[Line]


@router.post("/journal/validate")
def validate_entry(entry: Entry, user: User = Depends(current_user), db: Session = Depends(get_db)):
    result = acc.validate_journal_entry([l.model_dump() for l in entry.lines])
    if not result["valid"]:  # stealth assessment signal
        db.add(ProgressEvent(user_id=user.id, event_type="workbook_error", meta={"errors": result["errors"][:3]}))
        db.commit()
    return result


class Journal(BaseModel):
    entries: list[Entry]


def _ledger(entries: list[Entry]):
    try:
        return acc.post_to_ledger([e.model_dump() for e in entries])
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@router.post("/ledger")
def ledger(body: Journal, user: User = Depends(current_user)):
    return _ledger(body.entries)


@router.post("/trial-balance")
def trial_balance(body: Journal, user: User = Depends(current_user), db: Session = Depends(get_db)):
    tb = acc.trial_balance(_ledger(body.entries))
    if tb["balanced"] and tb["rows"]:
        gm.award_badge(db, user.id, "balanced_books")
        gm.touch_streak(db, user.id)
        db.commit()
    return tb


class StatementIn(BaseModel):
    balances: dict[str, tuple[str, float]]  # account -> (income|cogs|expense, amount)


@router.post("/income-statement")
def income_statement(body: StatementIn, user: User = Depends(current_user)):
    for acct, (kind, _) in body.balances.items():
        if kind not in ("income", "cogs", "expense"):
            raise HTTPException(422, f"{acct}: type must be income, cogs or expense")
    return acc.income_statement(body.balances)


class BalanceSheetIn(BaseModel):
    assets: dict[str, float]
    liabilities: dict[str, float]
    capital: float
    net_profit: float
    drawings: float = 0


@router.post("/balance-sheet")
def balance_sheet(body: BalanceSheetIn, user: User = Depends(current_user)):
    return acc.balance_sheet(body.assets, body.liabilities, body.capital, body.net_profit, body.drawings)


class RatioIn(BaseModel):
    current_assets: float
    current_liabilities: float
    inventory: float = 0
    net_profit: float
    revenue: float
    gross_profit: float
    total_assets: float
    equity: float


@router.post("/ratios")
def ratios(body: RatioIn, user: User = Depends(current_user)):
    return acc.ratios(**body.model_dump())
