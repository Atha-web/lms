"""Deterministic accounting engine behind the Digital Accounting Workbook.

Nothing here calls an LLM: balances and totals must be exact (blueprint: numerical answer
checking is simpler and higher-confidence than NL evaluation). All amounts use Decimal.
"""
from collections import defaultdict
from decimal import Decimal

# Normal balance side and statement placement for the standard chart of accounts template.
ACCOUNT_TYPES = {
    "asset": "debit", "expense": "debit", "drawings": "debit",
    "liability": "credit", "equity": "credit", "income": "credit",
}


def D(x) -> Decimal:
    return Decimal(str(x)).quantize(Decimal("0.01"))


def validate_journal_entry(lines: list[dict]) -> dict:
    """lines: [{account, debit, credit}]. Returns validity plus teaching feedback."""
    errors, hints = [], []
    if len(lines) < 2:
        errors.append("A journal entry needs at least two lines (one debit, one credit).")
    total_dr = sum((D(l.get("debit", 0)) for l in lines), Decimal(0))
    total_cr = sum((D(l.get("credit", 0)) for l in lines), Decimal(0))
    for i, l in enumerate(lines, 1):
        dr, cr = D(l.get("debit", 0)), D(l.get("credit", 0))
        if not str(l.get("account", "")).strip():
            errors.append(f"Line {i}: account name is missing.")
        if dr < 0 or cr < 0:
            errors.append(f"Line {i}: amounts cannot be negative.")
        if dr > 0 and cr > 0:
            errors.append(f"Line {i}: a line cannot have both a debit and a credit.")
        if dr == 0 and cr == 0:
            errors.append(f"Line {i}: enter a debit or a credit amount.")
    if total_dr != total_cr:
        diff = abs(total_dr - total_cr)
        errors.append(f"Debits ({total_dr}) do not equal credits ({total_cr}); difference {diff}.")
        side = "credit" if total_dr > total_cr else "debit"
        hints.append(f"Every transaction has equal debits and credits. You are short {diff} on the {side} side.")
    return {"valid": not errors, "total_debit": str(total_dr), "total_credit": str(total_cr),
            "errors": errors, "hints": hints}


def post_to_ledger(entries: list[dict]) -> dict:
    """entries: [{date?, narration?, lines:[{account,debit,credit}]}] -> T-accounts with running balances."""
    ledger: dict[str, list[dict]] = defaultdict(list)
    for e in entries:
        check = validate_journal_entry(e["lines"])
        if not check["valid"]:
            raise ValueError("Cannot post an invalid entry: " + "; ".join(check["errors"]))
        for l in e["lines"]:
            ledger[l["account"].strip()].append(
                {"date": e.get("date"), "narration": e.get("narration", ""),
                 "debit": D(l.get("debit", 0)), "credit": D(l.get("credit", 0))})
    result = {}
    for account, rows in ledger.items():
        running = Decimal(0)
        out = []
        for r in rows:
            running += r["debit"] - r["credit"]
            out.append({**r, "debit": str(r["debit"]), "credit": str(r["credit"]),
                        "balance": str(abs(running)), "side": "Dr" if running >= 0 else "Cr"})
        result[account] = {"rows": out, "balance": str(abs(running)), "side": "Dr" if running >= 0 else "Cr"}
    return result


def trial_balance(ledger: dict) -> dict:
    dr = cr = Decimal(0)
    rows = []
    for account, info in sorted(ledger.items()):
        bal = Decimal(info["balance"])
        d, c = (bal, Decimal(0)) if info["side"] == "Dr" else (Decimal(0), bal)
        dr, cr = dr + d, cr + c
        rows.append({"account": account, "debit": str(d), "credit": str(c)})
    return {"rows": rows, "total_debit": str(dr), "total_credit": str(cr), "balanced": dr == cr,
            "difference": str(abs(dr - cr))}


def income_statement(balances: dict[str, tuple[str, float]]) -> dict:
    """balances: {account: (type, amount)} for income/expense accounts (type: income|cogs|expense).
    Returns trading + profit & loss summary."""
    sales = sum((D(a) for t, a in balances.values() if t == "income"), Decimal(0))
    cogs = sum((D(a) for t, a in balances.values() if t == "cogs"), Decimal(0))
    expenses = sum((D(a) for t, a in balances.values() if t == "expense"), Decimal(0))
    gross = sales - cogs
    net = gross - expenses
    return {"revenue": str(sales), "cost_of_sales": str(cogs), "gross_profit": str(gross),
            "expenses": str(expenses), "net_profit": str(net)}


def balance_sheet(assets: dict[str, float], liabilities: dict[str, float], capital: float,
                  net_profit: float, drawings: float = 0) -> dict:
    total_assets = sum((D(v) for v in assets.values()), Decimal(0))
    total_liab = sum((D(v) for v in liabilities.values()), Decimal(0))
    closing_capital = D(capital) + D(net_profit) - D(drawings)
    equity_and_liab = closing_capital + total_liab
    return {"total_assets": str(total_assets), "total_liabilities": str(total_liab),
            "closing_capital": str(closing_capital), "total_equity_and_liabilities": str(equity_and_liab),
            "balanced": total_assets == equity_and_liab,
            "difference": str(abs(total_assets - equity_and_liab))}


def check_answer(submitted, expected, tolerance: float = 0.01) -> bool:
    try:
        return abs(D(submitted) - D(expected)) <= D(tolerance)
    except Exception:
        return False


def ratios(current_assets, current_liabilities, inventory, net_profit, revenue, gross_profit,
           total_assets, equity) -> dict:
    def safe(n, d):
        d = D(d)
        return None if d == 0 else str((D(n) / d).quantize(Decimal("0.01")))
    return {
        "current_ratio": safe(current_assets, current_liabilities),
        "quick_ratio": safe(D(current_assets) - D(inventory), current_liabilities),
        "gross_profit_margin_pct": safe(D(gross_profit) * 100, revenue),
        "net_profit_margin_pct": safe(D(net_profit) * 100, revenue),
        "roa_pct": safe(D(net_profit) * 100, total_assets),
        "roe_pct": safe(D(net_profit) * 100, equity),
    }
