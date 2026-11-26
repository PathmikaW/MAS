"""Supermarket agent: a REQUEST agent (slide 108) and a GOAL-BASED agent (slide 73).

Goal: always keep enough of every fruit on the shelves for its customers,
while staying within its budget.

Coordination by contracting (slide 130): the supermarket is the MANAGER of a
Contract-Net. It advertises the job (cfp), farmers bid (propose), and it
selects contractors with accept-proposal. When a bid is above its budget it
NEGOTIATES (slide 131) and relaxes its own constraint step by step.

It also LEARNS which suppliers it can trust ("Trust can be an issue", slide 130).
Personal ontology: demand, stock, budget prices, trust in each farmer.
"""

from ..ontology import (FRUITS, PROTOCOL_CNP, PROTOCOL_DELIVERY, PROTOCOL_NEGOTIATION)
from .base import FruitAgent, age_stock, stock_total, take_from_stock

NEGOTIATION_ROUNDS = 3


class Supermarket(FruitAgent):
    role = "supermarket"

    def __init__(self, name, location, demand, ctx):
        super().__init__(name, location, ctx)
        self.demand = dict(demand)                                # kg per day
        self.target_stock = {f: 1.5 * kg for f, kg in demand.items()}
        self.stock = {f: [[float(kg), 0]] for f, kg in demand.items()}
        # budget: target price and the maximum it will go to in negotiation
        self.target_price = {f: FRUITS[f]["base_price"] + 12.0 for f in demand}
        self.max_price = {f: round(self.target_price[f] * 1.12, 2) for f in demand}
        self.trust = {}                                           # farmer -> 0..1
        self.needs = {}
        self.proposals = {}                                       # fruit -> [(price, kg, farmer)]
        self.negotiations = {}                                    # conversation -> state
        self.ordered = {}                                         # (farmer, fruit) -> kg ordered today

    def services(self):
        return ["buy-fruit"]

    def get_trust(self, farmer):
        return self.trust.get(farmer, 0.9)

    # ------------------------------------------------------------ market day
    async def on_phase(self, phase):
        if phase == "day-start":
            self.serve_customers()
            await self.post_blackboard("needs", self.needs)
            await self.df_search([f"sell-{f}" for f in self.demand])
        elif phase == "cfp":
            await self.call_for_proposals()
        elif phase == "award":
            await self.award_contracts()
        elif phase == "day-end":
            for fruit in self.demand:
                self.ctx.rec.add(self.day, f"stock:{self.label}:{fruit}", stock_total(self.stock[fruit]))

    def serve_customers(self):
        for fruit, daily in self.demand.items():
            self.ctx.rec.add(self.day, f"waste:shop:{fruit}",
                             age_stock(self.stock[fruit], FRUITS[fruit]["shelf_life"]))
            wanted = round(daily * self.rng.uniform(0.9, 1.1), 1)
            sold = take_from_stock(self.stock[fruit], wanted)
            self.ctx.rec.add(self.day, f"sold:{self.label}:{fruit}", sold)
            self.ctx.rec.add(self.day, f"unmet:{self.label}:{fruit}", wanted - sold)
            self.ctx.rec.add(self.day, f"wanted:{self.label}:{fruit}", wanted)
        self.needs = {f: round(max(0.0, self.target_stock[f] - stock_total(self.stock[f])), 1)
                      for f in self.demand}

    async def call_for_proposals(self):
        self.proposals = {}
        for fruit, kg in self.needs.items():
            sellers = self.directory.get(f"sell-{fruit}", [])
            if kg <= 0 or not sellers:
                continue
            self.proposals[fruit] = []
            await self.send_acl(sellers, "cfp", PROTOCOL_CNP,
                                {"fruit": fruit, "kg": kg, "deliver_to": self.location},
                                f"{self.label}-{fruit}-D{self.day}")

    def score(self, price, farmer):
        """Lower is better: price, penalised when the farmer is not trusted."""
        return price * (1 + (1 - self.get_trust(farmer)) * 0.5)

    async def award_contracts(self):
        """Contract-Net manager: select contractors from the bids."""
        for fruit, bids in sorted(self.proposals.items()):
            remaining = self.needs[fruit]
            conversation = f"{self.label}-{fruit}-D{self.day}"
            for price, kg, farmer in sorted(bids, key=lambda b: (self.score(b[0], b[2]), b[2])):
                take = round(min(remaining, kg), 1)
                if take <= 0 or price > self.max_price[fruit] * 1.10:
                    await self.send_acl(farmer, "reject-proposal", PROTOCOL_CNP,
                                        {"fruit": fruit}, conversation)
                    continue
                remaining -= take
                if price <= self.target_price[fruit]:
                    await self.accept(farmer, fruit, take, price, conversation)
                else:
                    await self.start_negotiation(farmer, fruit, take, price)

    async def accept(self, farmer, fruit, kg, price, conversation):
        self.ordered[(farmer, fruit)] = kg
        await self.send_acl(farmer, "accept-proposal", PROTOCOL_CNP,
                            {"fruit": fruit, "kg": kg, "price": price, "deliver_to": self.location},
                            conversation)

    # ------------------------------------------------------------ negotiation
    def offer(self, fruit, rnd):
        """Constraint relaxation: the offer moves from target price towards max price."""
        t, m = self.target_price[fruit], self.max_price[fruit]
        return round(t + (m - t) * rnd / NEGOTIATION_ROUNDS, 2)

    async def start_negotiation(self, farmer, fruit, kg, asked):
        conversation = f"NEG-{self.label}-{farmer}-{fruit}-D{self.day}"
        self.negotiations[conversation] = {"farmer": farmer, "fruit": fruit, "kg": kg}
        self.ctx.rec.negotiation(self.day, conversation, farmer, "farmer", -1, asked, "propose")
        await self.send_offer(conversation, 0)

    async def send_offer(self, conversation, rnd):
        n = self.negotiations[conversation]
        price = self.offer(n["fruit"], rnd)
        self.ctx.rec.negotiation(self.day, conversation, self.label, "buyer", rnd, price, "propose")
        await self.send_acl(n["farmer"], "propose", PROTOCOL_NEGOTIATION,
                            {"fruit": n["fruit"], "price": price, "round": rnd,
                             "deliver_to": self.location}, conversation)

    async def on_negotiation(self, sender, performative, content, conversation):
        n = self.negotiations.get(conversation)
        if n is None:
            return
        cnp_conversation = f"{self.label}-{n['fruit']}-D{self.day}"
        if performative == "accept-proposal":            # farmer accepted our offer
            self.ctx.rec.negotiation(self.day, conversation, self.label, "buyer",
                                     content["round"], content["price"], "agreed")
            await self.accept(sender, n["fruit"], n["kg"], content["price"], cnp_conversation)
        elif performative == "propose":                  # farmer made a counter-offer
            rnd = content["round"] + 1
            if content["price"] <= self.offer(n["fruit"], min(rnd, NEGOTIATION_ROUNDS)):
                self.ctx.rec.negotiation(self.day, conversation, self.label, "buyer",
                                         content["round"], content["price"], "agreed")
                await self.accept(sender, n["fruit"], n["kg"], content["price"], cnp_conversation)
            elif rnd > NEGOTIATION_ROUNDS:
                self.ctx.rec.negotiation(self.day, conversation, self.label, "buyer",
                                         rnd, None, "failed")
                await self.send_acl(sender, "reject-proposal", PROTOCOL_NEGOTIATION,
                                    {"fruit": n["fruit"], "reason": "above my maximum budget"},
                                    conversation)
            else:
                await self.send_offer(conversation, rnd)
        elif performative == "reject-proposal":
            self.ctx.rec.negotiation(self.day, conversation, self.label, "buyer",
                                     None, None, "failed")

    # ------------------------------------------------------------ messages
    async def handle(self, sender, performative, protocol, content, conversation):
        if protocol == PROTOCOL_CNP and performative == "propose":
            self.proposals.setdefault(content["fruit"], []).append(
                (content["price"], content["kg"], sender))
        elif protocol == PROTOCOL_CNP and performative in ("inform", "failure"):
            # Learning: compare what was promised with what the farmer confirmed
            ordered = self.ordered.pop((sender, content["fruit"]), 0)
            got = content.get("kg", 0) if performative == "inform" else 0
            if ordered > 0 and got < ordered:
                shortfall = 1 - got / ordered
                self.trust[sender] = round(max(0.5, self.get_trust(sender) - 0.3 * shortfall), 3)
                self.ctx.rec.add(self.day, f"failed_orders:{self.label}", 1)
        elif protocol == PROTOCOL_NEGOTIATION:
            await self.on_negotiation(sender, performative, content, conversation)
        elif protocol == PROTOCOL_DELIVERY and performative == "inform":
            fruit, kg = content["fruit"], content["kg"]
            self.stock[fruit].append([kg, 0])
            seller = content["seller"]
            self.trust[seller] = round(min(1.0, self.get_trust(seller) + 0.02), 3)
            self.ctx.rec.add(self.day, f"delivered:{self.label}:{fruit}", kg)
            self.ctx.rec.add(self.day, f"spend:{self.label}", kg * content["price"])
