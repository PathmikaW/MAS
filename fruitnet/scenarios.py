"""Demonstration scenarios. Each scenario demonstrates named MAS features from
the lecture and saves its evidence (charts + message space) in output/<name>/.
"""

import os
from collections import Counter

from . import charts
from .message_space import BOLD, DIM, RESET
from .ontology import MAX_DAILY_PURCHASE_KG
from .simulation import SUPERMARKETS, TRANSPORTERS, run_simulation

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output")
SEED = 7


def heading(text):
    print(f"\n{BOLD}{'=' * 100}\n{text}\n{'=' * 100}{RESET}")


def explain(lines):
    print()
    for line in lines:
        print(f"  {BOLD}*{RESET} {line}")


def outdir(name):
    path = os.path.join(OUT, name)
    os.makedirs(path, exist_ok=True)
    return path


def saved(paths):
    print(f"\n{DIM}Evidence saved:{RESET}")
    for p in paths:
        print(f"  {p}")
    return paths


def totals(rec):
    days = sorted(rec.daily)
    unmet = sum(rec.total(d, "unmet:") for d in days)
    wanted = sum(rec.total(d, "wanted:") for d in days)
    waste = sum(rec.total(d, "waste:") for d in days)
    return unmet, wanted, waste


# ======================================================================= 1
async def communication():
    """Communication (FIPA-ACL), Contract-Net, sub-contracting, negotiation."""
    heading("SCENARIO 1 - COMMUNICATION, CONTRACT-NET COORDINATION AND NEGOTIATION\n"
            "Slides 83-88 (FIPA-ACL), 120-121 (communication modes), 130 (contracting), 131 (negotiation)")
    print("Message Space for Day 1 - all messages to/from Supermarket-Colombo, plus broadcasts "
          "and blackboard posts\n(=>> means one message addressed to many agents)\n")
    focus = "Supermarket-Colombo"

    def show(r):
        if r["day"] != 1:
            return False
        if r["protocol"] == "market-day":
            return r["phase"] in ("day-start", "cfp")
        return focus in (r["sender"], r["receiver"]) or r["protocol"] == "news"

    ctx = await run_simulation("communication", days=3, seed=SEED, show=show,
                               events={1: [{"event": "fuel_price", "fuel_price": 372.0}]})
    d = outdir("communication")
    ctx.space.save(os.path.join(d, "message_space.jsonl"))
    modes = Counter()
    for r in ctx.space.records:
        modes[r["mode"]] += 1
    perfs = Counter(r["performative"] for r in ctx.space.records)
    negs = [n for n in ctx.rec.negotiations if n["action"] in ("agreed", "failed")]
    explain([
        f"{len(ctx.space.records)} ACL messages in 3 days. Performatives used: {', '.join(sorted(perfs))}",
        f"Communication modes: peer-to-peer {modes['peer-to-peer']}, broadcast {modes['broadcast']}, "
        f"blackboard {modes['blackboard']} (slide 121)",
        "Contract-Net (slide 130): supermarket = manager advertises the job (cfp) -> farmers bid "
        "(propose/refuse) -> manager selects (accept/reject-proposal) -> contractor confirms (inform)",
        "A farmer who wins a contract SUB-CONTRACTS the transport to lorries with a 2nd Contract-Net",
        f"Negotiation (slide 131): {sum(1 for n in negs if n['action'] == 'agreed')} agreed, "
        f"{sum(1 for n in negs if n['action'] == 'failed')} failed - both sides relax constraints each round",
    ])
    return saved([
        charts.communication(ctx.space.records, os.path.join(d, "communication.png"),
                             "Communication: FIPA-ACL messages in 3 market days"),
        charts.negotiations(ctx.rec, os.path.join(d, "negotiation.png"),
                            "Negotiation by constraint relaxation: offers converge to a deal"),
        os.path.join(d, "message_space.jsonl"),
    ])


# ======================================================================= 2
async def coordination():
    """Organisational coordination: with vs without the Coordinator."""
    heading("SCENARIO 2 - COORDINATION: WITH vs WITHOUT THE COORDINATOR ('morning party', slide 126)\n"
            "Slides 126-129: prevent chaos, satisfy global constraints, organisational coordination")
    print(f"\n{BOLD}Run A - WITHOUT coordination{RESET}: every farmer selfishly harvests the crop "
          "with the best market price")
    a = await run_simulation("without", days=10, seed=SEED, coordination=False)
    print(f"\n{BOLD}Run B - WITH coordination{RESET}: Coordinator reads needs from the blackboard and "
          "sends harvest quotas (request)")
    b = await run_simulation("with", days=10, seed=SEED, coordination=True)
    ua, wa, xa = totals(a.rec)
    ub, wb, xb = totals(b.rec)
    explain([
        f"WITHOUT coordination: unmet demand {ua:,.0f} kg ({100 * ua / wa:.1f}%), waste {xa:,.0f} kg",
        f"WITH coordination:    unmet demand {ub:,.0f} kg ({100 * ub / wb:.1f}%), waste {xb:,.0f} kg",
        "Without coordination farmers chase the best price: too much mango (price falls, fruit "
        "spoils) and at first nobody brings bananas - chaos and waste of resources",
        "With coordination global constraints are satisfied: every fruit is available and nothing "
        "is wasted - the same agents achieve more as a team ((1+1)>2, slide 12)",
    ])
    d = outdir("coordination")
    return saved([charts.compare_runs({"Without coordination": a.rec, "With coordination": b.rec},
                                      os.path.join(d, "coordination.png"),
                                      "Coordination: 10 market days without vs with the Coordinator")])


# ======================================================================= 3
async def butterfly():
    """Butterfly effect: tiny disturbance in one place, large change far away."""
    heading("SCENARIO 3 - BUTTERFLY EFFECT (slides 14, 132)\n"
            "'A small disturbance in one location may cause large changes at a remote location'")
    rain = {"event": "rain", "location": "Embilipitiya", "harvest_factor": 0.95}
    print("Two runs with the SAME random seed. The only difference: in Run B a light rain at "
          "Embilipitiya on Day 2\nreduces that farm's harvest by 5% for ONE day.\n")
    print(f"{BOLD}Run A - normal{RESET}")
    a = await run_simulation("A", days=15, seed=SEED)
    print(f"\n{BOLD}Run B - light rain at Embilipitiya on Day 2{RESET}")
    b = await run_simulation("B", days=15, seed=SEED, events={2: [rain]})

    # Where and when did each agent's behaviour first change?
    def sent(ctx):
        out = {}
        for r in ctx.space.records:
            if r["protocol"] in ("market-day", "news"):
                continue
            out.setdefault((r["sender"], r["day"]), []).append(
                (r["performative"], r["receiver"], str(r["content"])))
        return out
    sa, sb = sent(a), sent(b)
    first = {}
    for key in sorted(set(sa) | set(sb), key=lambda k: k[1]):
        if sorted(sa.get(key, [])) != sorted(sb.get(key, [])) and key[0] not in first:
            first[key[0]] = key[1]
    print(f"\n{BOLD}Cascade - first day each agent behaved differently in Run B:{RESET}")
    for agent, day in sorted(first.items(), key=lambda x: (x[1], x[0])):
        print(f"  Day {day:2d}: {agent}")
    buyers = [s[0] for s in SUPERMARKETS]

    def gap(buyer):
        """Sum over days of |deliveries in B - deliveries in A|."""
        return sum(abs(sum(v for k, v in b.rec.daily[dd].items() if k.startswith(f"delivered:{buyer}")) -
                       sum(v for k, v in a.rec.daily[dd].items() if k.startswith(f"delivered:{buyer}")))
                   for dd in sorted(a.rec.daily))
    explain([
        "Disturbance: about 5% less harvest at ONE farm on ONE day (Embilipitiya, south of the island)",
        "Effect: daily deliveries differ by " + ", ".join(
            f"{s.replace('Supermarket-', '')} {gap(s):,.0f} kg" for s in buyers) + " (summed over 15 days)",
        "The change spreads through communication (orders fail), coordination (new quotas) and "
        "negotiation (prices adapt); trust learning makes it non-linear. Jaffna, at the "
        "other end of the island, changes from Day 5 although it never buys from Embilipitiya",
    ])
    d = outdir("butterfly")
    return saved([charts.butterfly(a.rec, b.rec, buyers, os.path.join(d, "butterfly.png"),
                                   "Butterfly effect: 5% less harvest at Embilipitiya on Day 2",
                                   markers=[(2, "rain")], labels=("Run A (no rain)", "Run B (light rain)"))])


# ======================================================================= 4
async def emergence():
    """Emergent properties: market price and supplier network."""
    heading("SCENARIO 4 - EMERGENT PROPERTIES & SELF-ORGANISATION (slides 14, 20, 104)\n"
            "'Global properties emerge from the interaction of components and are not present in any of them'")
    ctx = await run_simulation("emergence", days=15, seed=SEED)
    d = outdir("emergence")
    partners = Counter()
    for t in ctx.rec.trades:
        partners[(t["seller"], t["buyer"])] += t["kg"]
    top = sorted(partners.items(), key=lambda x: -x[1])[:4]
    explain([
        "NO agent decides the market price. Farmers only know their own stock; supermarkets only "
        "their own budget. The market price is the result of hundreds of negotiations.",
        "NO agent plans the supply network. Stable supplier relationships emerge from price, "
        "distance and trust learning, e.g. " +
        "; ".join(f"{s.replace('Farmer-', '')}->{b.replace('Supermarket-', '')} {kg / 1000:.1f} t"
                  for (s, b), kg in top),
    ])
    return saved([
        charts.market_price(ctx.rec, os.path.join(d, "market_price.png"),
                            "Emergent property: market price per fruit (set by no single agent)"),
        charts.supplier_network(ctx.rec, os.path.join(d, "supplier_network.png"),
                                "Emergent property: who supplies whom (self-organised network, 15 days)"),
    ])


# ======================================================================= 5
async def resilience():
    """Robustness / resilience: a lorry breaks down, a farmer leaves."""
    heading("SCENARIO 5 - SELF-ORGANISATION, RESILIENCE, ROBUSTNESS (slides 12, 15, 100-102)\n"
            "Complex (not complicated): remove parts and the system still works; no single point of failure")
    actions = {4: [("break", "Lorry-Dambulla")], 7: [("leave", "Farmer-Anuradhapura")]}
    watched = []

    def show(r):
        # Day 4: one transport Contract-Net of Farmer-Dambulla (cfp to 4 lorries, only 3 bid)
        if r["day"] == 4 and r["protocol"] == "transport-contract-net" and \
                r["performative"] in ("cfp", "propose") and "Farmer-Dambulla" in (r["sender"], r["receiver"]):
            if not watched:
                watched.append(r["conversation"])
            return r["conversation"] == watched[0]
        # Days 6-7: the Coordinator re-plans harvest quotas when a farmer leaves
        return r["day"] in (6, 7) and r["sender"] == "Coordinator" and r["protocol"] == "fipa-request"

    print("Message Space: Day 4 transport Contract-Net and Day 6-7 harvest quotas\n")
    base = await run_simulation("normal", days=12, seed=SEED, echo=False)
    ctx = await run_simulation("failures", days=12, seed=SEED, actions=actions, show=show)
    ub, wb, _ = totals(base.rec)
    uf, wf, _ = totals(ctx.rec)
    explain([
        "Day 4: Lorry-Dambulla breaks down without notice. It is still listed in the DF, so "
        "farmers' transport cfp reaches it, but it never bids - farmers simply choose another lorry",
        "Day 7: Farmer-Anuradhapura leaves -> deregistered from DF -> the Coordinator's quotas now "
        "go to 4 farmers instead of 5, and supermarkets stop sending it cfps",
        f"Customer demand met: normal run {100 * (1 - ub / wb):.1f}%, with failures "
        f"{100 * (1 - uf / wf):.1f}% - the system keeps working (complex, not complicated: "
        "'remove one kidney, a human can still live')",
    ])
    d = outdir("resilience")
    marks = [(4, "lorry breaks"), (7, "farmer leaves")]
    return saved([
        charts.service_level({"Normal run": base.rec, "With failures": ctx.rec},
                             os.path.join(d, "service_level.png"),
                             "Resilience: customer demand met while agents fail", markers=marks),
        charts.lorry_trips(ctx.rec, [t[0] for t in TRANSPORTERS], os.path.join(d, "lorry_trips.png"),
                           "Self-organisation: other lorries take over the deliveries", split_day=4),
    ])


# ======================================================================= 6
async def extensibility():
    """Extensibility + authentication: agents join at run time."""
    heading("SCENARIO 6 - EXTENSIBILITY & AUTHENTICATION (slides 102, 108-110)\n"
            "Loosely coupled agents: adding agents at run time is flexible; the message agent "
            "authenticates who may join")
    actions = {3: [("join-unknown",)], 4: [("join-supermarket",)]}
    watch = ("Unknown-Buyer", "Supermarket-Negombo")

    def show(r):
        return (r["day"] in (3, 4) and (r["sender"] in watch or r["receiver"] in watch)
                and r["protocol"] in ("fipa-request", "fipa-contract-net", "delivery")) \
            or (r["day"] == 4 and r["receiver"] == "Supermarket-Negombo" and r["protocol"] == "df-search")

    ctx = await run_simulation("extensibility", days=8, seed=SEED, actions=actions, show=show)
    days = sorted(ctx.rec.daily)
    neg = [sum(v for k, v in ctx.rec.daily[dd].items() if k.startswith("delivered:Supermarket-Negombo"))
           for dd in days]
    explain([
        "Day 3: Unknown-Buyer has no valid token -> Coordinator REFUSES registration; farmers refuse its cfp",
        "Day 4: Supermarket-Negombo opens -> registers (agree) -> finds farmers through the DF -> "
        "trades the same day. No other agent was changed or restarted.",
    ])
    d = outdir("extensibility")
    return saved([charts.daily_lines({"Supermarket-Negombo": (days, neg)},
                                     os.path.join(d, "new_agent.png"),
                                     "Extensibility: deliveries to a supermarket that joined on Day 4",
                                     "Fruit delivered (kg/day)", markers=[(4, "joins")])])


# ======================================================================= 7
async def governance():
    """Coordinator suspends an unethical (hoarding) agent."""
    heading("SCENARIO 7 - COORDINATOR CONTROL: SUSPENDING AN UNETHICAL AGENT (slides 108-110)\n"
            f"Market rule in the common ontology: no buyer may buy more than {MAX_DAILY_PURCHASE_KG} kg "
            "of one fruit per day")
    actions = {3: [("join-trader",)]}
    base = await run_simulation("normal", days=10, seed=SEED, echo=False)
    ctx = await run_simulation("hoarder", days=10, seed=SEED, actions=actions,
                               show=lambda r: r["protocol"] == "governance")
    days = sorted(ctx.rec.prices)

    def mango_unmet(rec):
        return [sum(v for k, v in rec.daily[dd].items() if k.startswith("unmet:") and k.endswith("mango"))
                for dd in days]
    explain([
        "Day 3: Trader-Pettah registers and outbids supermarkets, trying to buy 1,200 kg of mango a day",
        "Coordinator monitors deal reports -> first a WARNING, then SUSPENSION: removed from DF "
        "and farmers are told (broadcast) not to trade with it",
        "Mango shortage at supermarkets disappears after the suspension",
    ])
    d = outdir("governance")
    marks = [(3, "trader joins")]
    return saved([
        charts.daily_lines({"Normal market": (days, mango_unmet(base.rec)),
                            "With hoarding trader": (days, mango_unmet(ctx.rec))},
                           os.path.join(d, "mango_shortage.png"),
                           "Coordinator control: mango shortage caused by a hoarder",
                           "Unmet mango demand at supermarkets (kg/day)", markers=marks),
        charts.daily_lines({"Normal market": (days, [base.rec.prices[x]["mango"] for x in days]),
                            "With hoarding trader": (days, [ctx.rec.prices[x]["mango"] for x in days])},
                           os.path.join(d, "mango_price.png"),
                           "Coordinator control: mango market price", "Market price (Rs/kg)",
                           markers=marks),
    ])


SCENARIOS = {
    "communication": (communication, "Communication (FIPA-ACL), Contract-Net, Negotiation"),
    "coordination":  (coordination,  "Coordination: with vs without Coordinator ('morning party')"),
    "butterfly":     (butterfly,     "Butterfly effect: light rain in Embilipitiya"),
    "emergence":     (emergence,     "Emergent properties: market price + supplier network"),
    "resilience":    (resilience,    "Self-organisation / resilience: lorry breaks, farmer leaves"),
    "extensibility": (extensibility, "Extensibility + authentication: agents join at run time"),
    "governance":    (governance,    "Coordinator control: suspend a hoarding trader"),
}
