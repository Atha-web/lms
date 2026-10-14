"""Large practice tasks on maintaining accounts, with fresh numbers every time.

Every task is generated from a seed by plain arithmetic (nothing here calls an LLM), so the expected figures are exact
and a learner can always ask for "new numbers". A task has a scenario (text, with `a | b | c` lines for tables) and
parts; each part is a table whose input cells have an expected whole-rupee value. The server keeps the expected
values; the learner sends what they typed and gets each cell marked. Teaching text is original."""
import random
from dataclasses import dataclass, field

Cell = int | str | None  # int = input with this expected value, str = given text, None = empty cell


@dataclass
class Part:
    label: str
    title: str
    instruction: str
    columns: list[str]
    rows: list[tuple[str, list[Cell]]]
    marks: int
    working: list[str] = field(default_factory=list)


@dataclass
class Task:
    kind: str
    level: str  # "OL" or "AL"
    title: str
    scenario: str
    parts: list[Part]


def rs(n: int) -> str:
    return f"Rs. {n:,}"


def num(n: int) -> str:
    return f"{n:,}"


def _r(rng: random.Random, lo: int, hi: int, step: int = 500) -> int:
    return rng.randrange(lo // step, hi // step + 1) * step


# ---------------------------------------------------------------------------------------------------
# O/L: cash book
# ---------------------------------------------------------------------------------------------------
def cash_book(rng: random.Random) -> Task:
    cash, bank = _r(rng, 8000, 20000), _r(rng, 40000, 90000)
    sales, rent, dep, cheque_in, wages, goods, wd, cash_pur = (_r(rng, 12000, 30000), _r(rng, 6000, 12000), _r(rng, 10000, 20000),
        _r(rng, 15000, 40000), _r(rng, 4000, 9000), _r(rng, 8000, 25000), _r(rng, 3000, 8000), _r(rng, 2000, 6000))
    names = ["Perera", "Silva", "Fernando", "Kumar"]
    who = rng.choice(names)
    steps = [
        (f"2 June: Cash sales {rs(sales)}.", sales, 0, 0, 0),
        (f"4 June: Paid rent by cheque {rs(rent)}.", 0, 0, 0, rent),
        (f"7 June: Banked cash {rs(dep)} (a contra entry).", 0, dep, dep, 0),
        (f"10 June: Received a cheque {rs(cheque_in)} from {who}, banked at once.", 0, cheque_in, 0, 0),
        (f"14 June: Paid wages in cash {rs(wages)}.", 0, 0, wages, 0),
        (f"18 June: Bought goods by cheque {rs(goods)}.", 0, 0, 0, goods),
        (f"22 June: Withdrew {rs(wd)} from the bank for office use (a contra entry).", wd, 0, 0, wd),
        (f"27 June: Bought goods for cash {rs(cash_pur)}.", 0, 0, cash_pur, 0),
    ]
    rc = sum(s[1] for s in steps)
    rb = sum(s[2] for s in steps)
    pc = sum(s[3] for s in steps)
    pb = sum(s[4] for s in steps)
    while cash + rc - pc < 1000:  # the cash column must never go overdrawn
        cash += 1000
    cash_close, bank_close = cash + rc - pc, bank + rb - pb
    scenario = (f"Ruwan keeps a two-column cash book (cash and bank). On 1 June the cash balance was {rs(cash)} and the bank balance was "
                f"{rs(bank)}.\n\nTransactions in June:\n" + "\n".join(s[0] for s in steps))
    part = Part("(a)", "Totals and closing balances", "Write up the cash book, then fill in the totals for June and the closing balances carried down (c/d) on 30 June. "
                "Do not include the opening balances in the receipts total.", ["", "Cash (Rs.)", "Bank (Rs.)"],
                [("Total receipts during June (excluding the opening balance)", [rc, rb]),
                 ("Total payments during June", [pc, pb]),
                 ("Closing balance c/d on 30 June", [cash_close, bank_close])], 6,
                [f"Receipts: cash {num(rc)}, bank {num(rb)}.", f"Payments: cash {num(pc)}, bank {num(pb)}.",
                 f"Closing = opening + receipts - payments: cash {num(cash)} + {num(rc)} - {num(pc)} = {num(cash_close)}; bank {num(bank)} + {num(rb)} - {num(pb)} = {num(bank_close)}.",
                 "A contra entry appears on both sides: once as a receipt in one column and once as a payment in the other."])
    return Task("cash-book", "OL", "Two-column cash book", scenario, [part])


# ---------------------------------------------------------------------------------------------------
# O/L: ledger accounts and trial balance
# ---------------------------------------------------------------------------------------------------
def ledger_tb(rng: random.Random) -> Task:
    k = _r(rng, 150000, 300000, 5000)
    furn = _r(rng, 20000, 50000)
    p1 = _r(rng, 30000, 70000)
    s_cash = _r(rng, 20000, 50000)
    s_cr = _r(rng, 40000, 90000)
    p2 = p1 // 2 // 500 * 500
    d1 = s_cr // 2 // 500 * 500
    rent = _r(rng, 5000, 12000)
    sup, cus = rng.sample(["Silva", "Fernando", "Jayasinghe", "Wijeratne"], 2)
    cash = k - furn + s_cash - p2 + d1 - rent
    purchases, sales, debtors, creditors = p1, s_cash + s_cr, s_cr - d1, p1 - p2
    tx = [f"1 May: Ruwan starts business with {rs(k)} in cash.", f"2 May: Bought furniture for cash {rs(furn)}.",
          f"4 May: Bought goods on credit from {sup} {rs(p1)}.", f"6 May: Cash sales {rs(s_cash)}.",
          f"9 May: Sold goods on credit to {cus} {rs(s_cr)}.", f"12 May: Paid {sup} {rs(p2)} in cash.",
          f"15 May: {cus} paid {rs(d1)} in cash.", f"20 May: Paid rent in cash {rs(rent)}."]
    accounts = [("Cash", cash, 0), ("Furniture", furn, 0), ("Purchases", purchases, 0), ("Debtors (" + cus + ")", debtors, 0),
                ("Rent", rent, 0), ("Sales", 0, sales), ("Creditors (" + sup + ")", 0, creditors), ("Capital", 0, k)]
    dr, cr = sum(a[1] for a in accounts), sum(a[2] for a in accounts)
    assert dr == cr
    scenario = "Ruwan's transactions in May:\n" + "\n".join(tx)
    p_a = Part("(a)", "Closing balances", "Post the transactions to the ledger accounts, balance each account and enter the closing balance on its normal side "
               "(leave the other column blank).", ["Account", "Debit (Rs.)", "Credit (Rs.)"],
               [(n, [d, c]) for n, d, c in accounts], 8,
               [f"Cash = {num(k)} - {num(furn)} + {num(s_cash)} - {num(p2)} + {num(d1)} - {num(rent)} = {num(cash)} (debit).",
                f"Debtors = {num(s_cr)} - {num(d1)} = {num(debtors)}; creditors = {num(p1)} - {num(p2)} = {num(creditors)}.",
                "Assets and expenses have debit balances; capital, income and liabilities have credit balances."])
    p_b = Part("(b)", "Trial balance totals", "Add the two columns of your trial balance. They must agree.", ["", "Debit (Rs.)", "Credit (Rs.)"],
               [("Total", [dr, cr])], 2, [f"Debits {num(dr)} = credits {num(cr)}, so the trial balance agrees."])
    return Task("ledger-trial-balance", "OL", "Ledger accounts and trial balance", scenario, [p_a, p_b])


# ---------------------------------------------------------------------------------------------------
# O/L: petty cash (imprest)
# ---------------------------------------------------------------------------------------------------
def petty_cash(rng: random.Random) -> Task:
    float_ = _r(rng, 5000, 10000, 1000)
    cats = ["Postage", "Stationery", "Travel", "Refreshments", "Cleaning"]
    vouchers: list[tuple[str, str, int]] = []
    totals = {c: 0 for c in cats}
    for day in range(2, 29, 3):
        c = rng.choice(cats)
        a = _r(rng, 100, 900, 50)
        vouchers.append((f"{day} March", c, a))
        totals[c] += a
    spent = sum(totals.values())
    while spent > float_ - 500:  # keep the float larger than the spending
        float_ += 1000
    table = "Date | Voucher for | Amount (Rs.)\n" + "\n".join(f"{d} | {c} | {num(a)}" for d, c, a in vouchers)
    scenario = f"The office keeps a petty cash book on the imprest system with a float of {rs(float_)}. Petty cash vouchers for March:\n\n{table}"
    rows = [(c, [totals[c]]) for c in cats] + [("Total spent", [spent])]
    p_a = Part("(a)", "Analysis of spending", "Add up the vouchers under each heading.", ["Heading", "Amount (Rs.)"], rows, 5,
               [f"{c}: {num(totals[c])}" for c in cats if totals[c]] + [f"Total = {num(spent)}."])
    p_b = Part("(b)", "Restoring the float", "At the end of March the cashier asks the main cashier to restore the imprest.", ["", "Amount (Rs.)"],
               [("Cash in hand at 31 March", [float_ - spent]), ("Amount received from the main cashier to restore the float", [spent])], 3,
               [f"Cash in hand = float - spending = {num(float_)} - {num(spent)} = {num(float_ - spent)}.",
                "Under the imprest system the amount restored equals the amount spent, so the float is back to its fixed size."])
    return Task("petty-cash", "OL", "Petty cash book (imprest system)", scenario, [p_a, p_b])


# ---------------------------------------------------------------------------------------------------
# Final accounts of a sole trader (O/L simple, A/L with year-end adjustments)
# ---------------------------------------------------------------------------------------------------
def _final_accounts(rng: random.Random, adjustments: bool) -> Task:
    opening, closing = _r(rng, 20000, 60000, 1000), _r(rng, 20000, 60000, 1000)
    purchases = _r(rng, 180000, 320000, 5000)
    rent, wages, other = _r(rng, 20000, 40000, 1000), _r(rng, 30000, 60000, 1000), _r(rng, 8000, 20000, 1000)
    fa = rng.choice([80000, 100000, 120000, 160000, 200000])
    debtors, creditors, cash = _r(rng, 20000, 50000, 1000), _r(rng, 15000, 40000, 1000), _r(rng, 10000, 40000, 1000)
    drawings = _r(rng, 20000, 50000, 1000)
    pre, acc, bd = _r(rng, 2000, 6000, 500), _r(rng, 2000, 6000, 500), _r(rng, 1000, 4000, 500)
    rate = rng.choice([10, 20, 25])
    dep = fa * rate // 100
    exp_est = (rent - pre + wages + acc + other + dep + bd) if adjustments else rent + wages + other
    sales = purchases + opening - closing + exp_est + _r(rng, 40000, 90000, 5000)  # gross profit covers the expenses
    while True:
        dr = purchases + opening + rent + wages + other + fa + debtors + cash + drawings
        capital = dr - sales - creditors
        if capital >= 60000:
            break
        cash += 1000
    tb_lines = [("Sales", 0, sales), ("Purchases", purchases, 0), ("Inventory (stock) at 1 January", opening, 0), ("Rent", rent, 0),
                ("Wages", wages, 0), ("Other expenses", other, 0), ("Equipment at cost", fa, 0), ("Trade receivables (debtors)", debtors, 0),
                ("Trade payables (creditors)", 0, creditors), ("Cash at bank and in hand", cash, 0), ("Drawings", drawings, 0), ("Capital", 0, capital)]
    tb = "Account | Debit Rs. | Credit Rs.\n" + "\n".join(f"{n} | {num(d) if d else ''} | {num(c) if c else ''}" for n, d, c in tb_lines) + \
        f"\nTotal | {num(dr)} | {num(dr)}"
    cos = opening + purchases - closing
    gp = sales - cos
    if not adjustments:
        np_ = gp - rent - wages - other
        total_assets = fa + closing + debtors + cash
        cap_end = capital + np_ - drawings
        liabilities = creditors
        assert total_assets == cap_end + liabilities
        scenario = (f"Nimal is a sole trader. The trial balance of his shop at 31 December is:\n\n{tb}\n\nInventory (stock) at 31 December was valued at {rs(closing)}.")
        p_a = Part("(a)", "Income statement", "Prepare the income statement for the year and fill in these figures.", ["", "Amount (Rs.)"],
                   [("Cost of sales (opening stock + purchases - closing stock)", [cos]), ("Gross profit", [gp]),
                    ("Total expenses (rent + wages + other expenses)", [rent + wages + other]), ("Net profit", [np_])], 6,
                   [f"Cost of sales = {num(opening)} + {num(purchases)} - {num(closing)} = {num(cos)}.", f"Gross profit = {num(sales)} - {num(cos)} = {num(gp)}.",
                    f"Net profit = {num(gp)} - {num(rent + wages + other)} = {num(np_)}."])
        p_b = Part("(b)", "Statement of financial position", "Prepare the statement of financial position at 31 December.", ["", "Amount (Rs.)"],
                   [("Total assets (equipment + inventory + debtors + cash)", [total_assets]),
                    ("Closing capital (capital + net profit - drawings)", [cap_end]), ("Total of capital and liabilities", [cap_end + liabilities])], 4,
                   [f"Assets = {num(fa)} + {num(closing)} + {num(debtors)} + {num(cash)} = {num(total_assets)}.",
                    f"Closing capital = {num(capital)} + {num(np_)} - {num(drawings)} = {num(cap_end)}.",
                    f"Capital {num(cap_end)} + creditors {num(creditors)} = {num(cap_end + liabilities)}, equal to total assets."])
        return Task("final-accounts-simple", "OL", "Final accounts of a sole trader (simple)", scenario, [p_a, p_b])
    rent_adj, wages_adj = rent - pre, wages + acc
    exp = rent_adj + wages_adj + other + dep + bd
    np_ = gp - exp
    nca = fa - dep
    cur_assets = closing + (debtors - bd) + pre + cash
    cap_end = capital + np_ - drawings
    cur_liab = creditors + acc
    assert nca + cur_assets == cap_end + cur_liab
    scenario = (f"Nimal is a sole trader. The trial balance of his shop at 31 December is:\n\n{tb}\n\nAdjustments at 31 December:\n"
                f"1. Inventory (stock) at 31 December was {rs(closing)}.\n2. Rent paid in advance: {rs(pre)}.\n3. Wages owing: {rs(acc)}.\n"
                f"4. Depreciate the equipment at {rate}% of cost.\n5. A debtor owing {rs(bd)} cannot pay: write the debt off.")
    p_a = Part("(a)", "Income statement", "Prepare the income statement for the year ended 31 December and fill in these figures.", ["", "Amount (Rs.)"],
               [("Cost of sales", [cos]), ("Gross profit", [gp]), ("Rent expense for the year (after the prepayment)", [rent_adj]),
                ("Wages expense for the year (after the accrual)", [wages_adj]), ("Depreciation", [dep]),
                ("Total expenses (rent + wages + other + depreciation + bad debt)", [exp]), ("Net profit", [np_])], 9,
               [f"Cost of sales = {num(opening)} + {num(purchases)} - {num(closing)} = {num(cos)}; gross profit = {num(sales)} - {num(cos)} = {num(gp)}.",
                f"Rent = {num(rent)} - {num(pre)} prepaid = {num(rent_adj)}; wages = {num(wages)} + {num(acc)} owing = {num(wages_adj)}.",
                f"Depreciation = {num(fa)} x {rate}% = {num(dep)}; bad debt = {num(bd)}.",
                f"Expenses = {num(rent_adj)} + {num(wages_adj)} + {num(other)} + {num(dep)} + {num(bd)} = {num(exp)}; net profit = {num(gp)} - {num(exp)} = {num(np_)}."])
    p_b = Part("(b)", "Statement of financial position", "Prepare the statement of financial position at 31 December and fill in these figures.", ["", "Amount (Rs.)"],
               [("Equipment at carrying amount (cost - depreciation)", [nca]), ("Trade receivables after the bad debt", [debtors - bd]),
                ("Total current assets (inventory + receivables + prepayment + cash)", [cur_assets]),
                ("Closing capital (capital + net profit - drawings)", [cap_end]), ("Total current liabilities (creditors + accrued wages)", [cur_liab]),
                ("Total assets", [nca + cur_assets])], 11,
               [f"Equipment = {num(fa)} - {num(dep)} = {num(nca)}; receivables = {num(debtors)} - {num(bd)} = {num(debtors - bd)}.",
                f"Current assets = {num(closing)} + {num(debtors - bd)} + {num(pre)} + {num(cash)} = {num(cur_assets)}.",
                f"Closing capital = {num(capital)} + {num(np_)} - {num(drawings)} = {num(cap_end)}; current liabilities = {num(creditors)} + {num(acc)} = {num(cur_liab)}.",
                f"Total assets {num(nca + cur_assets)} = capital {num(cap_end)} + liabilities {num(cur_liab)}."])
    return Task("final-accounts", "AL", "Final accounts of a sole trader with year-end adjustments", scenario, [p_a, p_b])


def final_accounts_simple(rng: random.Random) -> Task:
    return _final_accounts(rng, False)


def final_accounts(rng: random.Random) -> Task:
    return _final_accounts(rng, True)


# ---------------------------------------------------------------------------------------------------
# Bank reconciliation (A/L full, O/L simple)
# ---------------------------------------------------------------------------------------------------
def _bank_rec(rng: random.Random, simple: bool) -> Task:
    cb = _r(rng, 40000, 120000)
    charges, interest = _r(rng, 300, 900, 50), 0
    dd = 0 if simple else _r(rng, 2000, 8000)
    interest = 0 if simple else _r(rng, 500, 2500, 50)
    unpresented = [_r(rng, 3000, 12000), _r(rng, 2000, 9000)]
    lodged = _r(rng, 5000, 20000)
    adj = cb - charges - dd + interest
    sb = adj + sum(unpresented) - lodged
    lines = [f"Balance per cash book at 30 April: {rs(cb)} (debit).", f"Balance per bank statement at 30 April: {rs(sb)} (credit).",
             f"Cheques written but not yet presented: no. 114 for {rs(unpresented[0])} and no. 115 for {rs(unpresented[1])}.",
             f"Takings banked on 30 April but not yet shown on the statement: {rs(lodged)}.", f"Bank charges {rs(charges)} are on the statement only."]
    if not simple:
        lines += [f"A direct debit for insurance {rs(dd)} is on the statement only.", f"Interest {rs(interest)} credited by the bank is on the statement only."]
    scenario = "The cash book and the bank statement of Kumari Stores do not agree at 30 April.\n" + "\n".join(f"- {l}" for l in lines)
    rows_a = [("Balance per cash book", [cb]), ("Less: bank charges", [charges])]
    work = [f"Start with the cash book {num(cb)}; deduct bank charges {num(charges)}."]
    if not simple:
        rows_a += [("Less: direct debit", [dd]), ("Add: interest received", [interest])]
        work.append(f"Deduct the direct debit {num(dd)}; add interest {num(interest)}.")
    rows_a.append(("Adjusted cash book balance", [adj]))
    work.append(f"Adjusted balance = {num(adj)}.")
    p_a = Part("(a)", "Update the cash book", "Enter each item (as a positive amount) and the adjusted cash book balance.", ["", "Amount (Rs.)"], rows_a, 6 if not simple else 4, work)
    p_b = Part("(b)", "Reconciliation statement", "Start from the bank statement balance and arrive at the adjusted cash book balance.", ["", "Amount (Rs.)"],
               [("Balance per bank statement", [sb]), ("Add: takings banked but not yet credited", [lodged]),
                ("Less: unpresented cheques (total)", [sum(unpresented)]), ("Adjusted balance (must equal part (a))", [adj])], 4,
               [f"{num(sb)} + {num(lodged)} - {num(sum(unpresented))} = {num(adj)}, which agrees with the adjusted cash book."])
    return Task("bank-reconciliation" if not simple else "bank-reconciliation-simple", "AL" if not simple else "OL", "Bank reconciliation statement", scenario, [p_a, p_b])


def bank_reconciliation(rng: random.Random) -> Task:
    return _bank_rec(rng, False)


def bank_reconciliation_simple(rng: random.Random) -> Task:
    return _bank_rec(rng, True)


# ---------------------------------------------------------------------------------------------------
# A/L: depreciation and disposal
# ---------------------------------------------------------------------------------------------------
def depreciation_disposal(rng: random.Random) -> Task:
    rate, cost = rng.choice([(20, 125000 * rng.randint(1, 2)), (25, 64000 * rng.randint(1, 3))])
    nbv, rows, work = cost, [], []
    for y in (1, 2, 3):
        d = nbv * rate // 100
        rows.append((f"Year {y}", [nbv, d, nbv - d]))
        work.append(f"Year {y}: {num(nbv)} x {rate}% = {num(d)}; carrying amount {num(nbv - d)}.")
        nbv -= d
    delta = rng.choice([-6000, -3000, -1500, 2000, 4000])
    proceeds = nbv + delta // 500 * 500
    result = proceeds - nbv
    scenario = (f"A machine was bought on 1 January Year 1 for {rs(cost)}. It is depreciated at {rate}% a year on the reducing balance method. "
                f"It was sold on 31 December Year 3 for {rs(proceeds)}, after the Year 3 depreciation was charged.")
    p_a = Part("(a)", "Depreciation schedule", "Complete the schedule for Years 1 to 3.", ["", "Opening carrying amount", "Depreciation", "Closing carrying amount"], rows, 9, work)
    p_b = Part("(b)", "Disposal", "Enter the profit (positive) or loss (negative) on disposal.", ["", "Amount (Rs.)"],
               [("Accumulated depreciation at disposal", [cost - nbv]), ("Profit (+) or loss (-) on disposal", [result])], 4,
               [f"Accumulated depreciation = {num(cost)} - {num(nbv)} = {num(cost - nbv)}.",
                f"Proceeds {num(proceeds)} - carrying amount {num(nbv)} = {num(result)} ({'profit' if result > 0 else 'loss'})."])
    return Task("depreciation-disposal", "AL", "Depreciation and disposal of a non-current asset", scenario, [p_a, p_b])


# ---------------------------------------------------------------------------------------------------
# A/L: partnership appropriation
# ---------------------------------------------------------------------------------------------------
def partnership(rng: random.Random) -> Task:
    ca, cb = _r(rng, 200000, 400000, 10000), _r(rng, 100000, 300000, 10000)
    ir = rng.choice([5, 8, 10])
    salary = _r(rng, 40000, 90000, 5000)
    a, b = rng.choice([(3, 2), (2, 1), (3, 1), (1, 1)])
    ia, ib = ca * ir // 100, cb * ir // 100
    unit = _r(rng, 20000, 60000, 5000)
    residual = unit * (a + b)
    np_ = ia + ib + salary + residual
    sa, sb = unit * a, unit * b
    scenario = (f"Asanka and Bhanu are partners. Capital: Asanka {rs(ca)}, Bhanu {rs(cb)}. The partnership agreement gives {ir}% a year interest on capital, "
                f"a salary of {rs(salary)} a year to Bhanu, and the remaining profit shared Asanka : Bhanu = {a} : {b}. Net profit for the year was {rs(np_)}.")
    p = Part("(a)", "Appropriation account", "Complete the appropriation of profit.", ["", "Asanka (Rs.)", "Bhanu (Rs.)"],
             [("Interest on capital", [ia, ib]), ("Salary", [0, salary]), ("Share of remaining profit", [sa, sb]), ("Total profit share", [ia + sa, ib + salary + sb])], 9,
             [f"Interest: {num(ca)} x {ir}% = {num(ia)}; {num(cb)} x {ir}% = {num(ib)}.", f"Remaining profit = {num(np_)} - {num(ia + ib)} - {num(salary)} = {num(residual)}.",
              f"Shared {a}:{b}: Asanka {num(sa)}, Bhanu {num(sb)}.", f"Totals: Asanka {num(ia + sa)}, Bhanu {num(ib + salary + sb)}; together {num(np_)}."])
    p_b = Part("(b)", "Residual profit", "How much profit was left to share in the ratio after interest and salary?", ["", "Amount (Rs.)"],
               [("Profit available to share", [residual])], 2, [f"{num(np_)} - interest {num(ia + ib)} - salary {num(salary)} = {num(residual)}."])
    return Task("partnership-appropriation", "AL", "Partnership appropriation of profit", scenario, [p, p_b])


# ---------------------------------------------------------------------------------------------------
# A/L: sales ledger control account
# ---------------------------------------------------------------------------------------------------
def control_account(rng: random.Random) -> Task:
    o, s = _r(rng, 40000, 90000), _r(rng, 200000, 400000)
    ret, cash_, disc, bad, dis = _r(rng, 3000, 9000), _r(rng, int((o + s) * 0.5), int((o + s) * 0.8)), _r(rng, 2000, 7000), _r(rng, 1000, 4000), _r(rng, 2000, 6000)
    closing = o + s + dis - ret - cash_ - disc - bad
    assert closing > 0
    missing = _r(rng, 1500, 5000, 500)
    scenario = (f"Sales ledger control account of Lanka Traders for June:\n\nItem | Rs.\nDebtors at 1 June | {num(o)}\nCredit sales | {num(s)}\nSales returns | {num(ret)}\n"
                f"Cash received from customers | {num(cash_)}\nDiscount allowed | {num(disc)}\nBad debts written off | {num(bad)}\nCheque dishonoured (customer's cheque returned) | {num(dis)}\n\n"
                f"The total of the individual debtors' balances before checking was {rs(closing - missing)}. A credit sale of {rs(missing)} was omitted from the individual ledger.")
    p_a = Part("(a)", "Control account", "Calculate the closing balance of the control account at 30 June.", ["", "Amount (Rs.)"],
               [("Total debits (opening balance + credit sales + dishonoured cheque)", [o + s + dis]),
                ("Total credits (returns + cash + discount + bad debts)", [ret + cash_ + disc + bad]), ("Closing balance at 30 June", [closing])], 6,
               [f"Debits = {num(o)} + {num(s)} + {num(dis)} = {num(o + s + dis)}.", f"Credits = {num(ret)} + {num(cash_)} + {num(disc)} + {num(bad)} = {num(ret + cash_ + disc + bad)}.",
                f"Closing = {num(o + s + dis)} - {num(ret + cash_ + disc + bad)} = {num(closing)}."])
    p_b = Part("(b)", "Agreeing the list of balances", "Correct the total of the individual balances so that it can be compared with the control account.", ["", "Amount (Rs.)"],
               [("Corrected total of individual debtors' balances", [closing])], 3,
               [f"{num(closing - missing)} + omitted sale {num(missing)} = {num(closing)}, which agrees with the control account."])
    return Task("control-account", "AL", "Sales ledger control account", scenario, [p_a, p_b])


# ---------------------------------------------------------------------------------------------------
# A/L: non-profit organisation
# ---------------------------------------------------------------------------------------------------
def non_profit(rng: random.Random) -> Task:
    rec = _r(rng, 100000, 180000, 5000)
    a0, a1 = _r(rng, 3000, 9000, 500), _r(rng, 3000, 9000, 500)
    p0, p1 = _r(rng, 2000, 7000, 500), _r(rng, 2000, 7000, 500)
    income = rec - a0 + a1 + p0 - p1
    donations, events = _r(rng, 10000, 30000, 1000), _r(rng, 20000, 50000, 1000)
    rent, salaries, dep = _r(rng, 20000, 40000, 1000), _r(rng, 40000, 70000, 1000), _r(rng, 5000, 15000, 1000)
    surplus = income + donations + events - rent - salaries - dep
    fund0 = _r(rng, 100000, 250000, 5000)
    scenario = (f"Green Valley Sports Club received {rs(rec)} in subscriptions during the year. Subscriptions in arrears at the start of the year were {rs(a0)} "
                f"(all received this year) and {rs(a1)} are in arrears at the end. Subscriptions received in advance at the start were {rs(p0)} and {rs(p1)} at the end.\n\n"
                f"Other information for the year: donations {rs(donations)}, profit from social events {rs(events)}, rent {rs(rent)}, "
                f"salaries {rs(salaries)}, depreciation {rs(dep)}. The accumulated fund at the start of the year was {rs(fund0)}.")
    p_a = Part("(a)", "Subscriptions for the year", "Calculate the subscriptions income for the income and expenditure account.", ["", "Amount (Rs.)"],
               [("Subscriptions received", [rec]), ("Less: arrears of last year received this year", [a0]), ("Add: arrears at the end of the year", [a1]),
                ("Add: received in advance last year (belongs to this year)", [p0]), ("Less: received in advance for next year", [p1]), ("Subscriptions income for the year", [income])], 6,
               [f"{num(rec)} - {num(a0)} + {num(a1)} + {num(p0)} - {num(p1)} = {num(income)}."])
    p_b = Part("(b)", "Surplus and accumulated fund", "Calculate the surplus (or deficit, as a negative number) and the closing accumulated fund.", ["", "Amount (Rs.)"],
               [("Total income (subscriptions + donations + events)", [income + donations + events]), ("Total expenses", [rent + salaries + dep]),
                ("Surplus (+) or deficit (-)", [surplus]), ("Accumulated fund at the end of the year", [fund0 + surplus])], 5,
               [f"Income = {num(income)} + {num(donations)} + {num(events)} = {num(income + donations + events)}; expenses = {num(rent + salaries + dep)}.",
                f"Surplus = {num(surplus)}; accumulated fund = {num(fund0)} + {num(surplus)} = {num(fund0 + surplus)}."])
    return Task("non-profit-accounts", "AL", "Income and expenditure account of a club", scenario, [p_a, p_b])


# ---------------------------------------------------------------------------------------------------
# A/L: incomplete records (statement of affairs)
# ---------------------------------------------------------------------------------------------------
def incomplete_records(rng: random.Random) -> Task:
    o_prem, o_stock, o_debt, o_cash = _r(rng, 100000, 200000, 5000), _r(rng, 20000, 50000, 1000), _r(rng, 10000, 30000, 1000), _r(rng, 5000, 20000, 1000)
    o_liab = _r(rng, 20000, 60000, 1000)
    cap0 = o_prem + o_stock + o_debt + o_cash - o_liab
    c_prem, c_stock, c_debt, c_cash = o_prem, _r(rng, 20000, 60000, 1000), _r(rng, 10000, 40000, 1000), _r(rng, 5000, 30000, 1000)
    c_liab = _r(rng, 20000, 60000, 1000)
    cap1 = c_prem + c_stock + c_debt + c_cash - c_liab
    drawings, introduced = _r(rng, 30000, 70000, 1000), _r(rng, 0, 20000, 5000)
    while cap1 - cap0 + drawings - introduced < 20000:
        c_cash += 5000
        cap1 = c_prem + c_stock + c_debt + c_cash - c_liab
    profit = cap1 - cap0 + drawings - introduced
    scenario = (f"Mala runs a small shop and does not keep full records. Her assets and liabilities were:\n\nItem | 1 January Rs. | 31 December Rs.\n"
                f"Premises | {num(o_prem)} | {num(c_prem)}\nInventory | {num(o_stock)} | {num(c_stock)}\nTrade receivables | {num(o_debt)} | {num(c_debt)}\n"
                f"Cash and bank | {num(o_cash)} | {num(c_cash)}\nTrade payables | {num(o_liab)} | {num(c_liab)}\n\nDuring the year she took {rs(drawings)} for private use"
                + (f" and put in {rs(introduced)} of extra capital." if introduced else " and introduced no extra capital."))
    p_a = Part("(a)", "Statement of affairs", "Calculate her capital at each date (assets - liabilities).", ["", "1 January (Rs.)", "31 December (Rs.)"],
               [("Total assets", [o_prem + o_stock + o_debt + o_cash, c_prem + c_stock + c_debt + c_cash]), ("Capital (net assets)", [cap0, cap1])], 5,
               [f"1 January: {num(o_prem + o_stock + o_debt + o_cash)} - {num(o_liab)} = {num(cap0)}.", f"31 December: {num(c_prem + c_stock + c_debt + c_cash)} - {num(c_liab)} = {num(cap1)}."])
    p_b = Part("(b)", "Profit for the year", "Use the change in capital to find the profit.", ["", "Amount (Rs.)"],
               [("Increase in capital (closing - opening)", [cap1 - cap0]), ("Add: drawings", [drawings]), ("Less: capital introduced", [introduced]), ("Net profit for the year", [profit])], 5,
               [f"Profit = closing capital - opening capital + drawings - capital introduced = {num(cap1)} - {num(cap0)} + {num(drawings)} - {num(introduced)} = {num(profit)}."])
    return Task("incomplete-records", "AL", "Profit from incomplete records", scenario, [p_a, p_b])


GENERATORS = {
    "cash-book": cash_book, "ledger-trial-balance": ledger_tb, "petty-cash": petty_cash, "final-accounts-simple": final_accounts_simple,
    "bank-reconciliation-simple": bank_reconciliation_simple, "final-accounts": final_accounts, "bank-reconciliation": bank_reconciliation,
    "depreciation-disposal": depreciation_disposal, "partnership-appropriation": partnership, "control-account": control_account,
    "non-profit-accounts": non_profit, "incomplete-records": incomplete_records,
}
# forecast topic (data/predictions.json) that each task practises, so the likelihood of being examined can be shown
FORECAST_TOPIC = {
    "ledger-trial-balance": "Journal, ledger & trial balance", "cash-book": "Petty cash & cash book", "petty-cash": "Petty cash & cash book",
    "final-accounts": "Sole trader financial statements", "final-accounts-simple": "Sole trader financial statements",
    "bank-reconciliation": "Bank reconciliation", "bank-reconciliation-simple": "Bank reconciliation", "depreciation-disposal": "Depreciation & PPE",
    "partnership-appropriation": "Partnership - operation & appropriation", "control-account": "Control accounts",
    "non-profit-accounts": "Non-profit organisations", "incomplete-records": "Incomplete records",
}


def make(kind: str, seed: int) -> Task:
    return GENERATORS[kind](random.Random(f"{kind}:{seed}"))


def public(task: Task) -> dict:
    """The task without any expected values."""
    return {"kind": task.kind, "level": task.level, "title": task.title, "scenario": task.scenario,
            "marks": sum(p.marks for p in task.parts),
            "parts": [{"label": p.label, "title": p.title, "instruction": p.instruction, "columns": p.columns, "marks": p.marks,
                       "rows": [{"label": lab, "cells": [({"i": True} if isinstance(c, int) else {"t": c or ""}) for c in cells]} for lab, cells in p.rows]}
                      for p in task.parts]}


def _num(v) -> float | None:
    s = str(v).strip().replace(",", "").replace("Rs.", "").replace("Rs", "").strip()
    if s == "":
        return 0.0
    try:
        return float(s)
    except ValueError:
        return None


def check(task: Task, answers: dict) -> dict:
    """answers: {"p0": {"r1c2": "123"}} (part index, row, column index in the row's cells). Blank counts as 0."""
    parts, got, total = [], 0, 0
    for pi, p in enumerate(task.parts):
        cells, correct, n = {}, 0, 0
        for ri, (_, row) in enumerate(p.rows):
            for ci, c in enumerate(row):
                if not isinstance(c, int):
                    continue
                n += 1
                v = _num(answers.get(f"p{pi}", {}).get(f"r{ri}c{ci}", ""))
                ok = v is not None and abs(v - c) < 0.5
                cells[f"r{ri}c{ci}"] = ok
                correct += ok
        marks = round(p.marks * correct / n) if n else 0
        parts.append({"cells": cells, "correct": correct, "inputs": n, "marks": marks, "max_marks": p.marks})
        got += marks
        total += p.marks
    return {"parts": parts, "score": got, "max_score": total, "all_correct": all(x["correct"] == x["inputs"] for x in parts)}


def solution(task: Task) -> dict:
    return {"parts": [{"values": {f"r{ri}c{ci}": c for ri, (_, row) in enumerate(p.rows) for ci, c in enumerate(row) if isinstance(c, int)},
                       "working": p.working} for p in task.parts]}
