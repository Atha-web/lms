"""Explains wrong quiz answers: what went wrong, how the question should be worked, and a similar worked example
with different numbers. Numeric examples come from small generators (fresh numbers each time, computed in code,
never by an LLM); conceptual topics use hand-written scenarios. Original teaching text, not past-paper content."""
import random
import re

# ---------------------------------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------------------------------
_NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def _numbers(text: str) -> list[float]:
    out = []
    for m in _NUM.findall(text or ""):
        try:
            out.append(float(m.replace(",", "")))
        except ValueError:
            pass
    return out


def n(v: float) -> str:
    """12,500 / 1.25 style formatting."""
    return f"{v:,.0f}" if abs(v - round(v)) < 1e-9 else f"{v:,.2f}".rstrip("0").rstrip(".")


def rs(v: float) -> str:
    return f"Rs. {n(v)}"


def _ex(title: str, problem: str, steps: list[str], answer: str) -> dict:
    return {"title": title, "problem": problem, "steps": steps, "answer": answer}


# ---------------------------------------------------------------------------------------------------
# numeric generators (new numbers every call)
# ---------------------------------------------------------------------------------------------------
def g_depreciation(r: random.Random) -> dict:
    life = r.choice([4, 5, 8, 10]); dep = r.choice([6, 8, 9, 12, 15]) * 1000
    res = r.choice([10, 20, 30]) * 1000; cost = dep * life + res
    return _ex("Straight-line depreciation",
               f"A delivery van costs {rs(cost)}, will be worth {rs(res)} after {life} years. Annual straight-line depreciation?",
               [f"Depreciable amount = cost - residual value = {n(cost)} - {n(res)} = {n(cost - res)}",
                f"Annual depreciation = depreciable amount / life = {n(cost - res)} / {life}"], rs(dep))


def g_equation(r: random.Random) -> dict:
    a = r.choice([450, 640, 780, 920]) * 1000; l = r.choice([120, 200, 310]) * 1000
    return _ex("Accounting equation",
               f"Assets are {rs(a)} and liabilities are {rs(l)}. What is the owner's capital?",
               ["Assets = Capital + Liabilities, so Capital = Assets - Liabilities", f"Capital = {n(a)} - {n(l)}"], rs(a - l))


def g_tb(r: random.Random) -> dict:
    cr = r.choice([61200, 73800, 92400, 105600]); d = r.choice([700, 900, 1250, 2300])
    return _ex("Trial balance difference",
               f"Trial balance debits total {rs(cr + d)}; credits total {rs(cr)}. By how much do they differ?",
               ["Difference = larger total - smaller total", f"{n(cr + d)} - {n(cr)}",
                "A difference means an error to find; the debit side is larger, so look for a missing credit."], rs(d))


def g_current_ratio(r: random.Random) -> dict:
    cl = r.choice([80, 120, 200, 250]) * 1000; k = r.choice([1.5, 2, 2.5]); ca = cl * k
    return _ex("Current ratio",
               f"Current assets {rs(ca)}; current liabilities {rs(cl)}. Calculate the current ratio.",
               ["Current ratio = current assets / current liabilities", f"{n(ca)} / {n(cl)}"], f"{n(k)} : 1")


def g_elasticity(r: random.Random) -> dict:
    dp = r.choice([5, 10, 8]); k = r.choice([0.5, 1.5, 3]); dq = dp * k
    kind = "elastic (greater than 1)" if k > 1 else "inelastic (less than 1)"
    return _ex("Price elasticity of demand",
               f"Price rises by {n(dp)}% and quantity demanded falls by {n(dq)}%. Find PED (ignore the sign) and say what it means.",
               ["PED = % change in quantity demanded / % change in price", f"{n(dq)}% / {n(dp)}%",
                f"{n(k)} is {kind}."], n(k))


def g_breakeven(r: random.Random) -> dict:
    p = r.choice([200, 300, 400]); vc = p - r.choice([50, 80, 100]); f = r.choice([240, 360, 480]) * 1000
    c = p - vc
    return _ex("Break-even point",
               f"A product sells at {rs(p)}, variable cost {rs(vc)} per unit, fixed costs {rs(f)}. Break-even units?",
               [f"Contribution per unit = {n(p)} - {n(vc)} = {n(c)}", f"Break-even units = fixed costs / contribution = {n(f)} / {n(c)}"],
               f"{n(f / c)} units")


def g_multiplier(r: random.Random) -> dict:
    mpc = r.choice([0.5, 0.6, 0.75, 0.8]); inj = r.choice([200, 500, 800])
    k = 1 / (1 - mpc)
    return _ex("The multiplier",
               f"MPC is {mpc}. Investment rises by Rs. {n(inj)} million. By how much does national income rise?",
               [f"Multiplier k = 1 / (1 - MPC) = 1 / (1 - {mpc}) = {n(k)}", f"Change in income = k x injection = {n(k)} x {n(inj)}"],
               f"Rs. {n(k * inj)} million")


def g_gdp(r: random.Random) -> dict:
    c, i, g, x, m = (r.choice(v) for v in ([500, 600, 700], [150, 200, 250], [100, 120, 140], [90, 110], [70, 80, 100]))
    return _ex("GDP by the expenditure method",
               f"C = {c}, I = {i}, G = {g}, exports = {x}, imports = {m} (Rs. billion). Find GDP.",
               ["GDP = C + I + G + (X - M)", f"= {c} + {i} + {g} + ({x} - {m})"], f"Rs. {n(c + i + g + x - m)} billion")


def g_gross_profit(r: random.Random) -> dict:
    s = r.choice([400, 500, 800]) * 1000; cos = int(s * r.choice([0.6, 0.7, 0.75]))
    gp = s - cos
    return _ex("Gross profit and margin",
               f"Sales {rs(s)}; cost of sales {rs(cos)}. Find gross profit and the gross profit margin.",
               [f"Gross profit = sales - cost of sales = {n(s)} - {n(cos)} = {n(gp)}", f"Margin = gross profit / sales x 100 = {n(gp)} / {n(s)} x 100"],
               f"{rs(gp)}; {n(100 * gp / s)}%")


def g_money_multiplier(r: random.Random) -> dict:
    rr = r.choice([0.1, 0.2, 0.25]); dep = r.choice([1000, 2000, 5000])
    return _ex("Money multiplier",
               f"Banks must hold a {int(rr * 100)}% reserve. A new deposit of Rs. {n(dep)} million is made. Maximum increase in deposits?",
               [f"Money multiplier = 1 / reserve ratio = 1 / {rr} = {n(1 / rr)}", f"Maximum deposits = {n(1 / rr)} x {n(dep)}"],
               f"Rs. {n(dep / rr)} million")


def g_payback(r: random.Random) -> dict:
    inv = r.choice([300, 400, 600]) * 1000; yrs = r.choice([3, 4, 5]); cf = inv // yrs
    return _ex("Payback period",
               f"A project costs {rs(inv)} and returns {rs(cf)} a year. What is the payback period?",
               ["Payback period = initial investment / annual cash inflow", f"{n(inv)} / {n(cf)}"], f"{yrs} years")


def g_overhead(r: random.Random) -> dict:
    h = r.choice([4000, 5000, 8000]); o = h * r.choice([30, 40, 50]); job = r.choice([120, 250, 400])
    rate = o / h
    return _ex("Overhead absorption rate",
               f"Budgeted overheads {rs(o)} and {n(h)} machine hours. A job uses {job} machine hours. How much overhead is charged to it?",
               [f"Absorption rate = overheads / machine hours = {n(o)} / {n(h)} = {rs(rate)} per hour", f"Overhead for the job = {n(rate)} x {job}"],
               rs(rate * job))


def g_partnership(r: random.Random) -> dict:
    p = r.choice([240, 300, 450]) * 1000; a, b = r.choice([(3, 2), (2, 1), (3, 1)])
    t = a + b
    return _ex("Sharing partnership profit",
               f"Profit is {rs(p)}, shared {a}:{b} between X and Y. How much does each get?",
               [f"Total shares = {a} + {b} = {t}", f"X = {a}/{t} x {n(p)} = {n(p * a / t)}", f"Y = {b}/{t} x {n(p)} = {n(p * b / t)}"],
               f"X {rs(p * a / t)}; Y {rs(p * b / t)}")


# ---------------------------------------------------------------------------------------------------
# hand-written conceptual / worked scenarios (fixed text)
# ---------------------------------------------------------------------------------------------------
S = {
    "journal": _ex("Recording a cash sale",
                   "A shop sells goods for Rs. 15,000 and receives cash. Which accounts are debited and credited?",
                   ["Find the two accounts: Cash and Sales.", "Cash increases (an asset goes up), so debit Cash.",
                    "Sales is income, and income increases with a credit, so credit Sales."], "Dr Cash 15,000; Cr Sales 15,000"),
    "debtors": _ex("Accounts that record money owed to us",
                   "Goods worth Rs. 8,000 are sold to a customer who will pay next month. Which account shows what the customer owes?",
                   ["The customer has not paid yet, so we have a claim on them.", "A claim on others is an asset: trade receivables (debtors).",
                    "Debit Trade receivables, credit Sales."], "Trade receivables (debtors), with a debit balance"),
    "source": _ex("Source documents",
                  "A customer returns damaged goods. Which document does the seller issue, and where is it first recorded?",
                  ["The seller reduces what the customer owes, so it gives them a credit.", "The document is a credit note.",
                   "It is first recorded in the sales returns book (returns inwards journal)."], "Credit note, recorded in the sales returns book"),
    "company": _ex("Retained earnings of a company",
                   "Opening retained earnings Rs. 300,000; profit for the year Rs. 600,000; dividends declared Rs. 200,000. Closing retained earnings?",
                   ["Start with opening retained earnings: 300,000.", "Add the profit for the year: 300,000 + 600,000 = 900,000.",
                    "Deduct dividends declared: 900,000 - 200,000."], "Rs. 700,000"),
    "nonprofit": _ex("Subscription income of a club",
                     "A society received Rs. 120,000 in subscriptions. Rs. 6,000 was for last year; Rs. 8,000 is still owed for this year; Rs. 5,000 was paid in advance for next year. Subscription income for the year?",
                     ["Start with cash received: 120,000.", "Remove last year's subscriptions: 120,000 - 6,000 = 114,000.",
                      "Add subscriptions still owed this year: 114,000 + 8,000 = 122,000.", "Remove subscriptions paid in advance: 122,000 - 5,000."], "Rs. 117,000"),
    "cashflow": _ex("Operating cash flow (indirect method)",
                    "Profit Rs. 200,000; depreciation Rs. 30,000; receivables rose Rs. 20,000; payables rose Rs. 10,000. Cash from operations?",
                    ["Start with profit: 200,000.", "Add back depreciation (non-cash): 230,000.",
                     "An increase in receivables ties up cash, so subtract: 210,000.", "An increase in payables keeps cash, so add: 220,000."], "Rs. 220,000"),
    "needs": _ex("Needs and wants",
                 "A family buys rice and then a new tablet. Which is a need and which is a want?",
                 ["A need is essential for survival or basic living.", "A want is something we would like but can live without.",
                  "Rice is a need; the tablet is a want (even if useful)."], "Rice = need; tablet = want"),
    "pestle": _ex("PESTLE and SWOT in practice",
                  "A bakery learns that the government will tax imported wheat flour. Which PESTLE factor is this, and is it an opportunity or a threat?",
                  ["A tax is a government decision: Political (and Economic, as it changes costs).", "It comes from outside the bakery, so it is external.",
                   "It raises costs for the bakery, so it is a threat."], "Political/Economic, external threat"),
    "ethics": _ex("Business ethics and CSR",
                  "A garment factory could save money by dumping dye into a river. Is this acceptable? Who is affected?",
                  ["Ask who is affected: local residents, fishers, the environment.", "Saving cost by harming others is unethical and may be illegal.",
                   "A socially responsible firm treats waste properly and reports on it."], "Unacceptable; use proper waste treatment"),
    "ebusiness": _ex("E-commerce or not?",
                     "A cake shop takes orders on a Facebook page and customers pay by card online. Is this e-commerce?",
                     ["E-commerce is buying and selling using electronic networks.", "Here the order and the payment happen online.",
                      "A business selling to consumers online is B2C e-commerce."], "Yes: B2C e-commerce"),
    "banking": _ex("Central bank policy rate",
                   "The central bank raises its policy interest rate. What usually happens to bank lending rates and borrowing?",
                   ["Banks' funding becomes dearer.", "They raise their lending rates.", "Borrowing becomes more expensive, so it tends to fall."],
                   "Lending rates rise; borrowing falls"),
    "forms": _ex("Choosing a form of business",
                 "Two friends want limited liability and a separate legal entity. Which form fits better: a partnership or a private limited company?",
                 ["A partnership has no separate legal existence and partners can be personally liable.",
                  "A private limited company is a separate legal entity and shareholders have limited liability."], "Private limited company"),
    "hrm": _ex("Recruitment and selection",
               "A shop advertises a cashier vacancy, receives 40 applications, then interviews 5. Which part is recruitment and which is selection?",
               ["Recruitment is attracting a pool of candidates.", "Selection is choosing the best candidate from that pool.",
                "Advertising and receiving applications = recruitment; interviewing and choosing = selection."], "Advertising = recruitment; interviews = selection"),
    "ict": _ex("Parts of an information system",
               "A supermarket till scans barcodes and prints a bill. Identify the input, process and output.",
               ["Input: the barcode scan.", "Process: look up the price and total the items.", "Output: the printed bill."], "Input scan; process calculate; output bill"),
    "insurance": _ex("Insurable interest",
                     "Nimal wants to insure his neighbour's house against fire. Will the insurer agree?",
                     ["Insurance needs insurable interest: a financial loss if the item is damaged.", "Nimal does not own the house or lose money if it burns.",
                      "So he has no insurable interest."], "No: no insurable interest"),
    "tradeb": _ex("Exchange rate and imports",
                  "The rupee falls from Rs. 300 to Rs. 330 per US dollar. What happens to the rupee price of a US$10 import?",
                  ["Before: 10 x 300 = Rs. 3,000.", "After: 10 x 330 = Rs. 3,300.", "Imports become dearer in rupees."], "Rises from Rs. 3,000 to Rs. 3,300"),
    "logistics": _ex("Choosing transport",
                     "Fresh fish must travel from Negombo to Kandy the same day. Which transport is best and why?",
                     ["The goods are perishable and time matters.", "Road transport is flexible and door to door.", "Use a refrigerated truck to keep the fish fresh."],
                     "Refrigerated road transport"),
    "mix": _ex("Planning the marketing mix",
               "A firm launches a herbal soap for young adults. Give one decision for each P.",
               ["Product: natural ingredients, attractive packaging.", "Price: priced slightly above ordinary soap to signal quality.",
                "Place: supermarkets and online.", "Promotion: social media and free samples."], "One decision for each of the 4Ps"),
    "operations": _ex("Types of production",
                      "A bakery bakes 200 loaves at a time, then switches to buns. Which production method is this?",
                      ["Job production makes a single item to order.", "Batch production makes groups of identical items.",
                       "Flow production is continuous. Here it is batch."], "Batch production"),
    "demand": _ex("A shift in demand",
                  "Incomes rise and a normal good becomes more popular. What happens to equilibrium price and quantity?",
                  ["Higher incomes increase demand for a normal good.", "The demand curve shifts right.", "At the old price there is excess demand, so price rises and quantity rises."],
                  "Price and quantity both rise"),
    "devel": _ex("Growth versus development",
                 "A country's GDP grows fast but literacy and life expectancy stay low. Has it developed?",
                 ["GDP growth measures output only.", "Development also covers health, education and living standards (for example the HDI).", "Without those, development is limited."],
                 "Growth without full development"),
    "fiscal": _ex("Budget deficit",
                  "Government spending is Rs. 4,000 million and revenue is Rs. 3,200 million. What is the budget balance?",
                  ["Balance = revenue - spending.", "3,200 - 4,000 = -800.", "Spending is higher than revenue, so it is a deficit."], "Deficit of Rs. 800 million"),
    "intervention": _ex("A price ceiling",
                        "Demand: Qd = 100 - 2P; supply: Qs = 20 + 2P. A ceiling of P = 15 is set. What happens?",
                        ["Equilibrium: 100 - 2P = 20 + 2P gives P = 20, Q = 60.", "The ceiling (15) is below 20, so it bites.",
                         "At 15: Qd = 70 and Qs = 50, so there is a shortage of 20."], "Shortage of 20 units"),
    "tradetheory": _ex("Comparative advantage",
                       "In a day, A can make 6 rice or 3 tea; B can make 4 rice or 4 tea. Who should make tea?",
                       ["Opportunity cost of 1 tea: A = 6/3 = 2 rice; B = 4/4 = 1 rice.", "B gives up less, so B has the comparative advantage in tea."], "B should specialise in tea"),
    "failure": _ex("Negative externalities",
                   "A factory pollutes a river. Why does the market over-produce its goods, and what can the government do?",
                   ["Private cost excludes the damage to others.", "Social cost = private cost + external cost, so output is too high.", "A tax equal to the external cost makes the firm pay for it."],
                   "Over-production; use a tax or regulation"),
    "perfect": _ex("Profit maximisation in perfect competition",
                   "A firm sells at the market price of Rs. 50. Its marginal cost is Rs. 50 at 100 units and Rs. 60 at 120 units. How many units should it produce?",
                   ["The firm is a price taker, so MR = price = 50.", "Profit is maximised where MC = MR.", "MC = 50 at 100 units."], "100 units"),
    "poverty": _ex("Head-count poverty rate",
                   "In a survey of 1,000 households, 180 are below the poverty line. What is the head-count poverty rate?",
                   ["Rate = households below the line / total households x 100.", "180 / 1,000 x 100."], "18%"),
    "costs": _ex("Total and average cost",
                 "Fixed cost Rs. 50,000; variable cost Rs. 30,000 for 500 units. Find total cost and average cost.",
                 ["Total cost = fixed + variable = 50,000 + 30,000 = 80,000.", "Average cost = total cost / output = 80,000 / 500."], "TC Rs. 80,000; AC Rs. 160"),
    "ppf": _ex("Opportunity cost on a PPF",
               "Moving along a PPF, an economy goes from 30 rice and 10 fish to 20 rice and 18 fish. What is the opportunity cost of one fish?",
               ["Rice given up = 30 - 20 = 10.", "Fish gained = 18 - 10 = 8.", "Opportunity cost = 10 / 8 rice per fish."], "1.25 rice per fish"),
    "opcost": _ex("Opportunity cost",
                  "Kamal can spend Saturday working for Rs. 3,000 or studying. He studies. What is his opportunity cost?",
                  ["Opportunity cost is the next best alternative given up.", "The alternative was working for Rs. 3,000."], "Rs. 3,000 (the foregone wages)"),
    "swot": _ex("Internal or external?",
                "A café notices a new competitor opening next door and also that its barista is highly skilled. Classify each in a SWOT.",
                ["Strengths and weaknesses are internal; opportunities and threats are external.", "The competitor comes from outside: a threat.", "The skilled barista is inside the café: a strength."],
                "Competitor = threat; skilled barista = strength"),
    "ratio_bs": _ex("Reading a ratio", "A firm's current ratio rises from 1.2 to 2.0. What does that say about liquidity?",
                    ["Current ratio = current assets / current liabilities.", "A higher ratio means more current assets per rupee of short-term debt.", "Liquidity has improved."], "Liquidity improved"),
}

# (keys searched in "topic + concept", generator or fixed example); first match wins
TOPIC_RULES: list[tuple[tuple[str, ...], object]] = [
    (("depreciation", "adjusting"), g_depreciation), (("accounting equation",), g_equation), (("trial balance",), g_tb),
    (("ratio",), g_current_ratio), (("elasticity",), g_elasticity), (("marginal costing", "cvp", "break-even"), g_breakeven),
    (("multiplier", "aggregate demand"), g_multiplier), (("national income",), g_gdp), (("financial management",), g_gross_profit),
    (("money & banking",), g_money_multiplier), (("capital investment",), g_payback), (("overheads",), g_overhead),
    (("partnership",), g_partnership), (("journal",), S["journal"]), (("ledger posting",), S["debtors"]), (("source documents",), S["source"]),
    (("company",), S["company"]), (("non-profit",), S["nonprofit"]), (("cash flow",), S["cashflow"]),
    (("needs, wants", "business concepts"), S["needs"]), (("pestle", "business environment"), S["pestle"]),
    (("ethics",), S["ethics"]), (("e-business",), S["ebusiness"]), (("financial institutions",), S["banking"]),
    (("forms of business",), S["forms"]), (("human resource",), S["hrm"]), (("information systems",), S["ict"]),
    (("insurance",), S["insurance"]), (("international trade theory",), S["tradetheory"]), (("balance of payments", "international trade"), S["tradeb"]),
    (("logistics",), S["logistics"]), (("marketing mix",), S["mix"]), (("operations",), S["operations"]),
    (("demand", "supply"), S["demand"]), (("development",), S["devel"]), (("fiscal",), S["fiscal"]),
    (("intervention",), S["intervention"]), (("market failure",), S["failure"]), (("perfect competition",), S["perfect"]),
    (("poverty",), S["poverty"]), (("production & costs",), S["costs"]), (("possibilities",), S["ppf"]),
    (("scarcity",), S["opcost"]), (("swot",), S["swot"]),
]
# fallbacks when only the question text is informative
TEXT_RULES: list[tuple[tuple[str, ...], object]] = [
    (("depreciation",), g_depreciation), (("elasticity",), g_elasticity), (("break-even", "break even"), g_breakeven),
    (("current ratio",), g_current_ratio), (("trial balance",), g_tb),     (("debtors", "owed to us"), S["debtors"]), (("opportunity cost",), S["opcost"]), (("swot",), S["swot"]),
    (("pestle",), S["pestle"]), (("four ps", "marketing mix"), S["mix"]), (("gdp",), g_gdp),
]


# ---------------------------------------------------------------------------------------------------
# how the student's attempt at an example is checked (by the frontend workspace)
# ---------------------------------------------------------------------------------------------------
# numeric examples: title -> [(label, which number of the answer string)]
_FIELDS: dict[str, list[tuple[str, int]]] = {
    "Straight-line depreciation": [("Annual depreciation (Rs.)", 0)], "Accounting equation": [("Capital (Rs.)", 0)],
    "Trial balance difference": [("Difference (Rs.)", 0)], "Current ratio": [("Current ratio (x : 1)", 0)],
    "Price elasticity of demand": [("PED", 0)], "Break-even point": [("Break-even (units)", 0)],
    "The multiplier": [("Rise in income (Rs. million)", 0)], "GDP by the expenditure method": [("GDP (Rs. billion)", 0)],
    "Gross profit and margin": [("Gross profit (Rs.)", 0), ("Margin (%)", 1)], "Money multiplier": [("Maximum deposits (Rs. million)", 0)],
    "Payback period": [("Payback (years)", 0)], "Overhead absorption rate": [("Overhead for the job (Rs.)", 0)],
    "Sharing partnership profit": [("X's share (Rs.)", 0), ("Y's share (Rs.)", 1)],
    "Retained earnings of a company": [("Closing retained earnings (Rs.)", 0)], "Subscription income of a club": [("Subscription income (Rs.)", 0)],
    "Operating cash flow (indirect method)": [("Cash from operations (Rs.)", 0)], "Exchange rate and imports": [("New rupee price (Rs.)", -1)],
    "Budget deficit": [("Size of the deficit (Rs. million)", 0)], "A price ceiling": [("Shortage (units)", 0)],
    "Profit maximisation in perfect competition": [("Units to produce", 0)], "Head-count poverty rate": [("Poverty rate (%)", 0)],
    "Total and average cost": [("Total cost (Rs.)", 0), ("Average cost (Rs.)", 1)], "Opportunity cost on a PPF": [("Rice per fish", 0)],
    "Opportunity cost": [("Opportunity cost (Rs.)", 0)],
}
# conceptual examples: title -> groups of keywords; every group needs at least one match in the student's answer
_KEYWORDS: dict[str, list[list[str]]] = {
    "Accounts that record money owed to us": [["receivable", "debtor"]],
    "Source documents": [["credit note"], ["returns inwards", "sales returns", "returns book"]],
    "Needs and wants": [["rice"], ["need"], ["tablet"], ["want"]],
    "PESTLE and SWOT in practice": [["political", "economic"], ["threat"]],
    "Business ethics and CSR": [["unethical", "unacceptable", "not acceptable", "no", "not"]],
    "E-commerce or not?": [["yes", "e-commerce", "b2c"]],
    "Central bank policy rate": [["rise", "increase", "higher", "up"], ["fall", "decrease", "lower", "reduce", "down"]],
    "Choosing a form of business": [["private limited", "limited company", "company"]],
    "Recruitment and selection": [["advertis"], ["recruit"], ["interview"], ["select"]],
    "Parts of an information system": [["scan", "barcode"], ["total", "calculat", "price"], ["bill", "receipt"]],
    "Insurable interest": [["no", "not"]],
    "Choosing transport": [["refrigerat", "cold"], ["road", "truck", "lorry"]],
    "Planning the marketing mix": [["product"], ["price"], ["place"], ["promotion"]],
    "Types of production": [["batch"]],
    "A shift in demand": [["rise", "increase", "up", "higher"]],
    "Growth versus development": [["no", "not", "limited"]],
    "Comparative advantage": [["b"]],
    "Negative externalities": [["tax", "regulat", "subsid", "law"]],
    "Internal or external?": [["threat"], ["strength"]],
    "Reading a ratio": [["improv", "better", "increase", "higher"]],
}
_ENTRY = {"Recording a cash sale": [
    {"account": "Cash", "aliases": ["cash at bank", "bank"], "side": "Dr", "amount": 15000},
    {"account": "Sales", "aliases": ["sales revenue", "revenue"], "side": "Cr", "amount": 15000}]}
_ABS = {"Budget deficit"}


def _check_for(ex: dict) -> dict | None:
    t = ex["title"]
    if t in _ENTRY:
        return {"type": "entry", "lines": _ENTRY[t]}
    if t in _FIELDS:
        nums = _numbers(ex["answer"])
        fields = []
        for label, idx in _FIELDS[t]:
            if idx >= len(nums) and idx != -1:
                return None
            v = nums[idx]
            fields.append({"label": label, "answer": v, "tol": 0.5 if abs(v - round(v)) < 1e-9 else 0.05, "abs": t in _ABS})
        return {"type": "fields", "fields": fields}
    if t in _KEYWORDS:
        return {"type": "text", "groups": _KEYWORDS[t]}
    return None


def _overlap(example: dict, text: str, answer=None) -> bool:
    """True if the example reuses the question's own figures (so it would not be a *different* example)."""
    mine = set(_numbers(example["problem"]))
    theirs = {x for x in _numbers(text) if x >= 10}
    if answer is not None:
        try:
            theirs.add(float(answer))
        except (TypeError, ValueError):
            pass
    return bool(mine & theirs)


def example_for(topic: str | None, concept: str | None, text: str, rng: random.Random | None = None, answer=None) -> dict | None:
    """A worked example on the same skill but with different numbers/context, or None if we have none."""
    rng = rng or random.Random()
    hay = f"{topic or ''} {concept or ''}".lower()
    low = (text or "").lower()
    for rules, hay_src in ((TOPIC_RULES, hay), (TEXT_RULES, low)):
        for keys, item in rules:
            if any(k in hay_src for k in keys):
                if not callable(item):
                    return {**item, "check": _check_for(item)}
                ex = item(rng)  # type: ignore[operator]
                for _ in range(30):  # re-draw until none of the question's figures are reused
                    if not _overlap(ex, text, answer):
                        break
                    ex = item(rng)  # type: ignore[operator]
                return {**ex, "check": _check_for(ex)}
    return None


# ---------------------------------------------------------------------------------------------------
# what went wrong
# ---------------------------------------------------------------------------------------------------
def _show(v) -> str:
    return "yes/true" if v is True else "no/false" if v is False else str(v)


def build(question_type: str, content: dict, submitted, topic: str | None, concept: str | None,
          rng: random.Random | None = None) -> dict | None:
    """Review block for a wrong or unanswered question (None for structured questions)."""
    if question_type == "structured":
        return None
    c = content
    explanation = c.get("explanation", "")
    skipped = submitted is None
    if question_type == "mcq":
        opts = c["options"]
        your = None if skipped else (opts[submitted] if isinstance(submitted, int) and 0 <= submitted < len(opts) else str(submitted))
        correct = opts[c["answer"]]
        why = f'You chose "{your}", but the correct choice is "{correct}".' if your else f'The correct choice is "{correct}".'
    elif question_type == "true_false":
        your = None if skipped else ("True" if submitted else "False")
        correct = "True" if c["answer"] else "False"
        why = f"The statement is {correct.lower()}."
    elif question_type == "numeric":
        correct = n(c["answer"])
        your = None if skipped else str(submitted)
        why = _numeric_why(c, submitted) if not skipped else ""
    else:  # fill_blank
        answers = c.get("answers", [])
        correct = answers[0] if answers else ""
        your = None if skipped else str(submitted)
        why = ""
    if skipped:
        why = ("You did not answer this question. " + why).strip()
    return {"your_answer": your, "correct_answer": correct, "why": why.strip(),
            "how": [s.strip() for s in re.split(r"(?<=\.)\s+(?=[A-Z(])", explanation) if s.strip()] if explanation else [],
            "example": example_for(topic, concept, c.get("text", ""), rng, c.get("answer"))}


def _numeric_why(c: dict, submitted) -> str:
    try:
        got = float(submitted)
    except (TypeError, ValueError):
        return "Your answer was not a number."
    ans = float(c["answer"])
    if ans and abs(got + ans) < 1e-9:
        return "You have the right size but the wrong sign; check which way the difference should go."
    if ans and got and abs(got * ans - 1) < 0.02:
        return "It looks like you divided the wrong way round (you inverted the ratio)."
    if ans and got and any(abs(got * k - ans) < 1e-6 * max(1, abs(ans)) for k in (10, 100, 1000, 0.1, 0.01, 0.001)):
        return "The digits are right but the decimal place or units are off."
    if got in _numbers(c.get("text", "")):
        return "You gave a figure straight from the question; the working still has to be done."
    if ans and abs(got - ans) / abs(ans) < 0.1:
        return "Close, but not exact. Re-check the arithmetic or rounding."
    return f"Your answer {n(got)} does not match the working."


def shown_answers(question_type: str, content: dict, submitted) -> tuple[str | None, str | None]:
    """(what the learner answered, the correct answer) as display text, for the results screen."""
    c = content
    if submitted is None:
        your = None
    elif question_type == "mcq":
        opts = c.get("options", [])
        your = opts[submitted] if isinstance(submitted, int) and 0 <= submitted < len(opts) else str(submitted)
    elif question_type == "true_false":
        your = "True" if submitted else "False"
    else:
        your = str(submitted)
    if question_type == "mcq":
        correct = c["options"][c["answer"]]
    elif question_type == "true_false":
        correct = "True" if c["answer"] else "False"
    elif question_type == "numeric":
        correct = n(c["answer"])
    elif question_type == "fill_blank":
        correct = (c.get("answers") or [""])[0]
    else:
        correct = c.get("model_answer")
    return your, correct
