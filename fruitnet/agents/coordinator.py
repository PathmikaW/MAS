"""Coordinator agent = the Message Agent of the Request/Resource/Message
architecture (lecture slides 108-110).

Duties taken from the lecture:
  * initialise agents, manage profiles      -> registration + Directory Facilitator (DF)
  * authenticate a request agent to join    -> registration token check
  * suspend / terminate unethical agents    -> anti-hoarding rule
  * owns the common ontology                -> blackboard with market prices, fuel price
  * organisational (hierarchical) coordination (slide 129)
                                            -> daily harvest quotas for farmers
The market price on the blackboard is NOT decided by the Coordinator. It only
publishes the average of the prices that buyers and farmers agreed on, so the
market price is an emergent property of their negotiations.
"""

from collections import defaultdict

from ..ontology import (FRUITS, MAX_DAILY_PURCHASE_KG, PROTOCOL_BLACKBOARD,
                        PROTOCOL_DEAL_REPORT, PROTOCOL_DF, PROTOCOL_GOVERNANCE,
                        PROTOCOL_REQUEST, REGISTRATION_TOKEN, INITIAL_FUEL_PRICE)
from .base import FruitAgent


class Coordinator(FruitAgent):
    role = "coordinator"
    registers = False

    def __init__(self, ctx, location="Colombo"):
        super().__init__("Coordinator", location, ctx)
        self.df = {}               # name -> profile (Directory Facilitator)
        self.suspended = set()
        self.warned = set()
        self.deals_today = []
        self.needs = {}            # posted by supermarkets on the blackboard
        self.farm_stock = {}       # posted by farmers on the blackboard
        # Blackboard: shared, readable by every agent (slide 121)
        self.blackboard = {
            "market_price": {f: v["base_price"] + 15 for f, v in FRUITS.items()},
            "fuel_price": INITIAL_FUEL_PRICE,
        }

    # ------------------------------------------------------------ messages
    async def handle(self, sender, performative, protocol, content, conversation):
        if protocol == PROTOCOL_REQUEST and content.get("action") == "register":
            await self.on_register(sender, content)
        elif protocol == PROTOCOL_REQUEST and content.get("action") == "deregister":
            self.df.pop(sender, None)
            await self.send_acl(sender, "agree", PROTOCOL_REQUEST, {"action": "deregister"})
            self.ctx.space.event(f"{sender} left the market (deregistered from DF)", "leave")
        elif protocol == PROTOCOL_DF and performative == "query-ref":
            results = {s: sorted(n for n, p in self.df.items() if s in p["services"])
                       for s in content["services"]}
            await self.send_acl(sender, "inform", PROTOCOL_DF, {"results": results})
        elif protocol == PROTOCOL_BLACKBOARD and performative == "query-ref":
            await self.send_acl(sender, "inform", PROTOCOL_BLACKBOARD, {"board": self.blackboard})
        elif protocol == PROTOCOL_BLACKBOARD and performative == "inform":
            if content["post"] == "needs":
                self.needs[sender] = content["needs"]
            elif content["post"] == "stock":
                self.farm_stock[sender] = content["stock"]
        elif protocol == PROTOCOL_DEAL_REPORT:
            self.deals_today.append(content)

    async def on_news(self, content):
        if "fuel_price" in content:
            self.blackboard["fuel_price"] = content["fuel_price"]

    async def on_register(self, sender, content):
        """Authenticate the agent, then add its profile to the DF (yellow pages)."""
        if content.get("token") != REGISTRATION_TOKEN or sender in self.suspended:
            await self.send_acl(sender, "refuse", PROTOCOL_REQUEST,
                                {"action": "register", "reason": "authentication failed"})
            self.ctx.space.event(f"Coordinator REFUSED {sender}: authentication failed", "refuse")
            return
        profile = {k: v for k, v in content.items() if k not in ("action", "token")}
        self.df[sender] = profile
        await self.send_acl(sender, "agree", PROTOCOL_REQUEST, {"action": "register"})
        if self.day > 0:
            self.ctx.space.event(f"{sender} joined the platform at {content['location']} "
                                 f"(registered in DF)", "join")

    # ------------------------------------------------------------ market day
    async def on_phase(self, phase):
        if phase == "plan" and self.ctx.coordination:
            await self.send_harvest_quotas()
        elif phase == "day-end":
            await self.update_market_price()
            await self.check_market_rules()
            self.deals_today, self.needs, self.farm_stock = [], {}, {}

    async def send_harvest_quotas(self):
        """Organisational coordination (slide 129): tell each farmer how much of each
        fruit to bring, so that all fruits are available and nothing is wasted
        (the 'morning party' example, slide 126)."""
        farmers = {n: p for n, p in self.df.items() if p["role"] == "farmer"}
        need = defaultdict(float)
        for needs in self.needs.values():
            for fruit, kg in needs.items():
                need[fruit] += kg
        for stock in self.farm_stock.values():
            for fruit, kg in stock.items():
                need[fruit] -= kg
        capacity = {n: p["capacity"] for n, p in farmers.items()}
        quotas = {n: {} for n in farmers}
        growers = {f: sorted(n for n, p in farmers.items() if f in p["crops"]) for f in FRUITS}
        # fruits with fewer growers are planned first
        for fruit in sorted(FRUITS, key=lambda f: (len(growers[f]), f)):
            remaining = max(0.0, need[fruit])
            total_cap = sum(capacity[g] for g in growers[fruit])
            if remaining <= 0 or total_cap <= 0:
                continue
            for g in growers[fruit]:
                q = min(capacity[g], round(remaining * capacity[g] / total_cap))
                quotas[g][fruit] = q
                capacity[g] -= q
        for farmer in sorted(quotas):
            await self.send_acl(farmer, "request", PROTOCOL_REQUEST,
                                {"action": "harvest-quota", "quota": quotas[farmer]})

    async def update_market_price(self):
        """Market price = kg-weighted average of today's agreed prices."""
        by_fruit = defaultdict(lambda: [0.0, 0.0])
        for d in self.deals_today:
            by_fruit[d["fruit"]][0] += d["kg"] * d["price"]
            by_fruit[d["fruit"]][1] += d["kg"]
        for fruit, (value, kg) in by_fruit.items():
            if kg > 0:
                self.blackboard["market_price"][fruit] = round(value / kg, 2)
        self.ctx.rec.market_price(self.day, dict(self.blackboard["market_price"]))

    async def check_market_rules(self):
        """Detect unethical behaviour: buying more than the anti-hoarding limit."""
        bought = defaultdict(float)
        for d in self.deals_today:
            bought[(d["buyer"], d["fruit"])] += d["kg"]
        for (buyer, fruit), kg in sorted(bought.items()):
            if kg <= MAX_DAILY_PURCHASE_KG or buyer in self.suspended:
                continue
            if buyer not in self.warned:
                self.warned.add(buyer)
                await self.send_acl(buyer, "inform", PROTOCOL_GOVERNANCE, {
                    "status": "warning", "reason": f"bought {kg:.0f} kg {fruit} "
                    f"(limit {MAX_DAILY_PURCHASE_KG} kg/day) - hoarding"})
                self.ctx.space.event(f"Coordinator WARNED {buyer}: bought {kg:.0f} kg of "
                                     f"{fruit} in one day (limit {MAX_DAILY_PURCHASE_KG})", "warn")
            else:
                self.suspended.add(buyer)
                self.df.pop(buyer, None)
                await self.send_acl(buyer, "inform", PROTOCOL_GOVERNANCE,
                                    {"status": "suspended", "reason": "repeated hoarding"})
                farmers = sorted(n for n, p in self.df.items() if p["role"] == "farmer")
                await self.send_acl(farmers, "inform", PROTOCOL_GOVERNANCE, {"blacklist": buyer})
                self.ctx.space.event(f"Coordinator SUSPENDED {buyer} (repeated hoarding), "
                                     f"removed from DF and farmers told not to trade", "suspend")
