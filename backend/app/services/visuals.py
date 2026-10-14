"""Deterministic visual explanations for the tutor. A visual is a small JSON spec the frontend draws as SVG
or boxes (supply/demand curves, T-accounts, SWOT, ...). It is chosen by keywords, so it works offline and
accounting figures never pass through an LLM. Returns None when a picture would not help."""
import re
from decimal import Decimal, InvalidOperation

# --- amounts -------------------------------------------------------------------------------------
_AMOUNT = re.compile(r"(?:rs\.?|lkr)\s*([\d,]+(?:\.\d{1,2})?)|\b(\d{1,3}(?:,\d{3})+|\d{4,})(?:\.\d{1,2})?\b", re.I)


def _amount(message: str) -> tuple[str, bool]:
    """The first rupee amount in the question (formatted), or an illustrative 10,000."""
    m = _AMOUNT.search(message)
    if m:
        raw = (m.group(1) or m.group(2)).replace(",", "")
        try:
            return f"{Decimal(raw):,.2f}", True
        except InvalidOperation:
            pass
    return "10,000.00", False


def _t(title: str, accounts: list[tuple[str, list[tuple[str, str]], list[tuple[str, str]]]], amt_given: bool, note: str) -> dict:
    return {
        "kind": "taccounts", "title": title,
        "accounts": [{"name": n, "debit": [{"label": l, "amount": a} for l, a in d],
                      "credit": [{"label": l, "amount": a} for l, a in c]} for n, d, c in accounts],
        "caption": note + ("" if amt_given else " Figures are illustrative."),
    }


# --- economics charts -----------------------------------------------------------------------------
def _chart(title: str, lines: list[dict], marks: list[dict], caption: str) -> dict:
    return {"kind": "chart", "title": title, "x": "Quantity", "y": "Price", "lines": lines, "marks": marks, "caption": caption}


def _elasticity() -> dict:
    return _chart("Price elasticity of demand",
                  [{"label": "Inelastic", "points": [[35, 90], [65, 10]], "tone": "alt"},
                   {"label": "Elastic", "points": [[10, 70], [90, 30]], "tone": "demand"}],
                  [{"label": "Same starting price", "at": [50, 50]}],
                  "From the same price, a price change moves the quantity a little on the steep curve "
                  "(inelastic) and a lot on the flat curve (elastic).")


def _demand_shift() -> dict:
    return _chart("An increase in demand",
                  [{"label": "D0", "points": [[10, 90], [90, 10]], "tone": "demand"},
                   {"label": "D1", "points": [[30, 90], [100, 20]], "tone": "demand", "dashed": True},
                   {"label": "S", "points": [[10, 10], [90, 90]], "tone": "supply"}],
                  [{"label": "E0", "at": [50, 50]}, {"label": "E1", "at": [60, 60]}],
                  "A rise in demand shifts the curve right (D0 to D1). Equilibrium moves from E0 to E1: a higher "
                  "price and a higher quantity.")


def _supply_shift() -> dict:
    return _chart("An increase in supply",
                  [{"label": "S0", "points": [[10, 10], [90, 90]], "tone": "supply"},
                   {"label": "S1", "points": [[25, 10], [100, 85]], "tone": "supply", "dashed": True},
                   {"label": "D", "points": [[10, 90], [90, 10]], "tone": "demand"}],
                  [{"label": "E0", "at": [50, 50]}, {"label": "E1", "at": [57.5, 42.5]}],
                  "A rise in supply shifts the curve right (S0 to S1). Equilibrium moves from E0 to E1: a lower "
                  "price and a higher quantity.")


def _equilibrium() -> dict:
    return _chart("Market equilibrium",
                  [{"label": "D", "points": [[10, 90], [90, 10]], "tone": "demand"},
                   {"label": "S", "points": [[10, 10], [90, 90]], "tone": "supply"}],
                  [{"label": "E", "at": [50, 50]}],
                  "Demand slopes down, supply slopes up. They meet at the equilibrium price and quantity, "
                  "where there is no shortage or surplus.")


# --- boxes / flows ---------------------------------------------------------------------------------
def _boxes(title: str, layout: str, boxes: list[tuple[str, str, str]], caption: str, ops: list[str] | None = None) -> dict:
    return {"kind": "boxes", "title": title, "layout": layout, "ops": ops or [], "caption": caption,
            "boxes": [{"title": t, "body": b, "tone": tone} for t, b, tone in boxes]}


def _swot() -> dict:
    return _boxes("SWOT analysis", "grid2", [
        ("Strengths", "Internal positives: skilled staff, strong brand, low costs.", "ok"),
        ("Weaknesses", "Internal negatives: weak cash flow, old equipment.", "bad"),
        ("Opportunities", "External positives: new markets, growing demand, new technology.", "brand"),
        ("Threats", "External negatives: new competitors, rising costs, policy changes.", "sun")],
        "Strengths and weaknesses come from inside the business; opportunities and threats come from outside.")


def _mix() -> dict:
    return _boxes("Marketing mix (4Ps)", "grid2", [
        ("Product", "What is sold: quality, features, brand, packaging.", "brand"),
        ("Price", "What the customer pays: list price, discounts, credit terms.", "sun"),
        ("Place", "How it reaches the customer: shops, distributors, online.", "ok"),
        ("Promotion", "How customers hear about it: advertising, sales promotion, PR.", "lilac")],
        "The four Ps must work together to fit the target customer.")


def _porter() -> dict:
    return _boxes("Porter's Five Forces", "five", [
        ("Rivalry among competitors", "Centre of the industry: how intense is the competition?", "brand"),
        ("Threat of new entrants", "How easy is it for new firms to enter?", "sun"),
        ("Bargaining power of suppliers", "Can suppliers push up prices?", "lilac"),
        ("Bargaining power of buyers", "Can customers push prices down?", "ok"),
        ("Threat of substitutes", "Can customers switch to a different product?", "bad")],
        "The stronger the forces, the less profitable the industry tends to be.")


def _pestle() -> dict:
    return _boxes("PESTLE analysis", "grid3", [
        ("Political", "Government policy, stability, taxes.", "brand"), ("Economic", "Inflation, interest rates, exchange rate.", "sun"),
        ("Social", "Population, lifestyle, culture.", "ok"), ("Technological", "New technology, automation, internet.", "lilac"),
        ("Legal", "Laws and regulations a firm must follow.", "bad"), ("Environmental", "Climate, waste, sustainability rules.", "ok")],
        "PESTLE scans the external environment around a business.")


def _equation() -> dict:
    return _boxes("The accounting equation", "row", [
        ("Assets", "What the business owns (cash, stock, equipment).", "brand"),
        ("Capital", "What the owner has put in, plus retained profit.", "ok"),
        ("Liabilities", "What the business owes (loans, creditors).", "sun")],
        "Every transaction keeps both sides equal, so the statement of financial position always balances.", ops=["=", "+"])


def _tb() -> dict:
    return _boxes("Trial balance", "row", [
        ("Total of debit balances", "Assets and expenses (and drawings).", "brand"),
        ("Total of credit balances", "Liabilities, capital and income.", "ok")],
        "Under double entry every debit has an equal credit, so the two totals must agree. If they do not, "
        "there is an error to find (it can still hide errors that do not affect the totals).", ops=["="])


def _cycle() -> dict:
    return {"kind": "flow", "title": "The accounting cycle", "steps": [
        {"title": "Transaction", "body": "A business event with a source document."},
        {"title": "Journal", "body": "Record the debit and credit."},
        {"title": "Ledger", "body": "Post to each account."},
        {"title": "Trial balance", "body": "Check debits equal credits."},
        {"title": "Final accounts", "body": "Income statement and financial position."}],
        "caption": "Each step feeds the next."}


def _t_accounts(low: str, message: str) -> dict | None:
    amt, given = _amount(message)
    if "credit sale" in low or "sale on credit" in low or "sold on credit" in low:
        return _t("Credit sale", [("Debtors (asset)", [("Sales", amt)], []), ("Sales (income)", [], [("Debtors", amt)])],
                  given, "Debit the account that gains value (debtors owe us), credit the income earned.")
    if "cash sale" in low:
        return _t("Cash sale", [("Cash (asset)", [("Sales", amt)], []), ("Sales (income)", [], [("Cash", amt)])],
                  given, "Cash comes in, so debit cash; credit sales income.")
    if "credit purchase" in low or "purchase on credit" in low or "bought on credit" in low:
        return _t("Credit purchase", [("Purchases (expense)", [("Creditors", amt)], []), ("Creditors (liability)", [], [("Purchases", amt)])],
                  given, "Debit purchases (the cost), credit creditors (we now owe the supplier).")
    if "depreciation" in low:
        return _t("Depreciation for the year", [("Depreciation expense", [("Accumulated depreciation", amt)], []),
                                                 ("Accumulated depreciation", [], [("Depreciation expense", amt)])],
                  given, "The expense reduces profit; the credit builds up against the asset's cost.")
    if "bad debt" in low:
        return _t("Writing off a bad debt", [("Bad debts expense", [("Debtors", amt)], []), ("Debtors (asset)", [], [("Bad debts", amt)])],
                  given, "The debtor will not pay: expense it and remove it from debtors.")
    if "drawings" in low:
        return _t("Owner's drawings", [("Drawings", [("Cash", amt)], []), ("Cash (asset)", [], [("Drawings", amt)])],
                  given, "Money taken out by the owner reduces capital; it is not a business expense.")
    return None


def pick(message: str) -> dict | None:
    """The visual (if any) that best explains this question."""
    low = " ".join(message.lower().split())
    if "elastic" in low:
        return _elasticity()
    if re.search(r"(increase|decrease|rise|fall|change|shift)\w* (in )?supply|supply shift|shift in supply", low):
        return _supply_shift()
    if re.search(r"(increase|decrease|rise|fall|change|shift)\w* (in )?demand|demand shift|shift in demand", low):
        return _demand_shift()
    if any(k in low for k in ("equilibrium", "demand and supply", "supply and demand", "demand curve", "supply curve", "law of demand", "law of supply")):
        return _equilibrium()
    if "swot" in low:
        return _swot()
    if "porter" in low or "five forces" in low:
        return _porter()
    if "pestle" in low:
        return _pestle()
    if "marketing mix" in low or re.search(r"\b4 ?ps?\b", low):
        return _mix()
    if "accounting equation" in low:
        return _equation()
    if "trial balance" in low:
        return _tb()
    if "accounting cycle" in low:
        return _cycle()
    return _t_accounts(low, message)
