"""Farmer agent: a RESOURCE agent (slide 108) and a UTILITY-BASED agent (slide 74).

The farmer is self-interested (SMAS, slide 96): it wants the best price, but it
also weighs how close its fruit is to spoiling. When fruit is about to spoil, a
lower price is still "worth" more than throwing the fruit away, so it relaxes
its constraints faster during negotiation (slide 131).

Personal ontology: crops, capacity, stock batches, asking prices, blacklist.
"""

from ..ontology import (FRUITS, PROTOCOL_CNP, PROTOCOL_DEAL_REPORT,
                        PROTOCOL_DELIVERY, PROTOCOL_GOVERNANCE, PROTOCOL_NEGOTIATION,
                        PROTOCOL_REQUEST, PROTOCOL_TRANSPORT, transport_cost_per_kg)
from .base import COORDINATOR, FruitAgent, age_stock, stock_total, take_from_stock

NEGOTIATION_ROUNDS = 3


class Farmer(FruitAgent):
    role = "farmer"

    def __init__(self, name, location, crops, capacity, ctx):
        super().__init__(name, location, ctx)
        self.crops = list(crops)
        self.capacity = capacity
        self.ask = {c: float(FRUITS[c]["base_price"]) for c in crops}  # farm-gate asking price
        self.stock = {c: [] for c in crops}       # list of [kg, age_in_days]
        self.quota = None                          # harvest quota from Coordinator
        self.harvest_factor = 1.0                  # weather effect for today
        self.buyers = set()                        # registered buyers (from DF)
        self.blacklist = set()
        self.orders = []                           # accepted proposals waiting for allocation
        self.shipments = {}                        # order_id -> shipment waiting for a lorry
        self.transport_bids = {}                   # order_id -> [(cost, lorry)]
        self.today = {}

    def services(self):
        return [f"sell-{c}" for c in self.crops]

    def profile(self):
        return {"crops": self.crops, "capacity": self.capacity}

    # ------------------------------------------------------------ market day
    async def on_phase(self, phase):
        if phase == "day-start":
            for crop in self.crops:
                spoiled = age_stock(self.stock[crop], FRUITS[crop]["shelf_life"])
                self.ctx.rec.add(self.day, f"waste:farm:{crop}", spoiled)
            self.today = {c: {"available": 0.0, "sold": 0.0, "turned_away": 0.0} for c in self.crops}
            await self.post_blackboard("stock", {c: stock_total(self.stock[c]) for c in self.crops})
            await self.read_blackboard()
            await self.df_search(["buy-fruit", "transport"])
        elif phase == "harvest":
            await self.harvest()
        elif phase == "allocate":
            await self.allocate_orders()
        elif phase == "transport":
            await self.choose_transport()
        elif phase == "day-end":
            self.adapt_prices()

    async def harvest(self):
        if self.quota is not None:
            # Coordinated: follow the quota given by the Coordinator
            plan = {c: min(self.quota.get(c, 0), self.capacity) for c in self.crops}
        else:
            # Not coordinated: self-interested choice -> harvest only the crop with
            # the best market price on the blackboard
            prices = self.board.get("market_price", {})
            best = max(self.crops, key=lambda c: (prices.get(c, 0), c))
            plan = {c: (self.capacity if c == best else 0) for c in self.crops}
        for crop, kg in plan.items():
            kg = round(kg * self.harvest_factor, 1)
            if kg > 0:
                self.stock[crop].append([kg, 0])
                self.ctx.rec.add(self.day, f"harvest:{crop}", kg)
            self.today[crop]["available"] = stock_total(self.stock[crop])
        self.quota = None
        self.harvest_factor = 1.0

    def quote(self, fruit, deliver_to):
        """Delivered price = farm-gate ask + estimated transport cost per kg."""
        return round(self.ask[fruit] + transport_cost_per_kg(self.location, deliver_to, self.fuel_price), 2)

    def reservation_price(self, fruit, deliver_to):
        """Lowest acceptable delivered price. Utility: older stock -> lower reservation."""
        batches = self.stock[fruit]
        oldest = max((age for _kg, age in batches), default=0)
        urgency = oldest / FRUITS[fruit]["shelf_life"]
        transport = transport_cost_per_kg(self.location, deliver_to, self.fuel_price)
        return round(self.ask[fruit] * (0.92 - 0.08 * urgency) + transport, 2)

    # ------------------------------------------------------------ messages
    async def handle(self, sender, performative, protocol, content, conversation):
        if protocol == PROTOCOL_REQUEST and content.get("action") == "harvest-quota":
            self.quota = content["quota"]
            await self.send_acl(sender, "agree", PROTOCOL_REQUEST, {"action": "harvest-quota"})
        elif protocol == PROTOCOL_CNP and performative == "cfp":
            await self.on_cfp(sender, content, conversation)
        elif protocol == PROTOCOL_CNP and performative == "accept-proposal":
            self.orders.append({"buyer": sender, "conversation": conversation, **content})
        elif protocol == PROTOCOL_NEGOTIATION and performative == "propose":
            await self.on_counter_offer(sender, content, conversation)
        elif protocol == PROTOCOL_TRANSPORT and performative == "propose":
            self.transport_bids.setdefault(content["order_id"], []).append((content["cost"], sender))
        elif protocol == PROTOCOL_GOVERNANCE and "blacklist" in content:
            self.blacklist.add(content["blacklist"])
        elif protocol == PROTOCOL_DELIVERY:
            pass  # lorry confirms the delivery

    async def on_cfp(self, sender, content, conversation):
        """Contract-Net participant: answer a call for proposals."""
        fruit = content["fruit"]
        buyers = set(self.directory.get("buy-fruit", []))
        if sender not in buyers or sender in self.blacklist:
            await self.send_acl(sender, "refuse", PROTOCOL_CNP,
                                {"fruit": fruit, "reason": "not a registered buyer"}, conversation)
            return
        available = stock_total(self.stock.get(fruit, []))
        if fruit not in self.crops or available <= 0:
            await self.send_acl(sender, "refuse", PROTOCOL_CNP,
                                {"fruit": fruit, "reason": "no stock"}, conversation)
            return
        await self.send_acl(sender, "propose", PROTOCOL_CNP, {
            "fruit": fruit, "kg": round(min(available, content["kg"]), 1),
            "price": self.quote(fruit, content["deliver_to"])}, conversation)

    async def on_counter_offer(self, sender, content, conversation):
        """Negotiation by constraint relaxation (slide 131): each round the farmer
        lowers its price a step towards its reservation price."""
        fruit, offer, rnd = content["fruit"], content["price"], content["round"]
        start = self.quote(fruit, content["deliver_to"])
        reserve = self.reservation_price(fruit, content["deliver_to"])
        counter = round(start - (start - reserve) * min(rnd, NEGOTIATION_ROUNDS) / NEGOTIATION_ROUNDS, 2)
        if offer >= counter:
            reply, body = "accept-proposal", {"fruit": fruit, "price": offer, "round": rnd}
        elif rnd >= NEGOTIATION_ROUNDS:
            reply, body = "reject-proposal", {"fruit": fruit, "reason": "below my reservation price"}
        else:
            reply, body = "propose", {"fruit": fruit, "price": counter, "round": rnd}
        self.ctx.rec.negotiation(self.day, conversation, self.label, "farmer", rnd,
                                 body.get("price"), reply)
        await self.send_acl(sender, reply, PROTOCOL_NEGOTIATION, body, conversation)

    # ------------------------------------------------------------ allocation
    async def allocate_orders(self):
        """Several buyers may accept the same stock. Sell to the best price first
        (self-interested), then tell the others the order failed."""
        lorries = self.directory.get("transport", [])
        for order in sorted(self.orders, key=lambda o: (-o["price"], o["buyer"])):
            fruit, want = order["fruit"], order["kg"]
            if order["buyer"] in self.blacklist:
                got = 0.0
            else:
                got = round(take_from_stock(self.stock[fruit], want), 1)
            self.today[fruit]["sold"] += got
            self.today[fruit]["turned_away"] += want - got
            if got <= 0:
                await self.send_acl(order["buyer"], "failure", PROTOCOL_CNP,
                                    {"fruit": fruit, "reason": "sold out"}, order["conversation"])
                continue
            await self.send_acl(order["buyer"], "inform", PROTOCOL_CNP,
                                {"fruit": fruit, "kg": got, "price": order["price"],
                                 "status": "confirmed" if got >= want else "partially confirmed"},
                                order["conversation"])
            await self.send_acl(COORDINATOR, "inform", PROTOCOL_DEAL_REPORT,
                                {"buyer": order["buyer"], "seller": self.label, "fruit": fruit,
                                 "kg": got, "price": order["price"]})
            self.ctx.rec.trade(self.day, self.label, order["buyer"], fruit, got, order["price"])
            # The farmer is now a contractor and sub-contracts the transport (slide 130)
            order_id = f"{order['conversation']}-{self.label}"
            self.shipments[order_id] = {"buyer": order["buyer"], "fruit": fruit, "kg": got,
                                        "price": order["price"], "to": order["deliver_to"]}
            await self.send_acl(lorries, "cfp", PROTOCOL_TRANSPORT,
                                {"order_id": order_id, "from": self.location,
                                 "to": order["deliver_to"], "kg": got}, order_id)
        self.orders = []

    async def choose_transport(self):
        for order_id, shipment in sorted(self.shipments.items()):
            bids = sorted(self.transport_bids.get(order_id, []))
            if not bids:
                self.ctx.space.event(f"{self.label}: no lorry available for {order_id}", "no-lorry")
                continue
            cost, best = bids[0]
            await self.send_acl(best, "accept-proposal", PROTOCOL_TRANSPORT,
                                {"order_id": order_id, "seller": self.label, **shipment,
                                 "from": self.location}, order_id)
            losers = [lorry for _c, lorry in bids[1:]]
            await self.send_acl(losers, "reject-proposal", PROTOCOL_TRANSPORT,
                                {"order_id": order_id}, order_id)
            self.ctx.rec.add(self.day, "transport_cost", cost)
        self.shipments, self.transport_bids = {}, {}

    def adapt_prices(self):
        """Learning / adaptation: raise the price when buyers were turned away,
        lower it when a lot of fruit is left unsold."""
        for crop, t in self.today.items():
            base = FRUITS[crop]["base_price"]
            left = stock_total(self.stock[crop])
            if t["turned_away"] > 0:
                self.ask[crop] *= 1.06
            elif t["available"] > 0 and left / t["available"] > 0.3:
                self.ask[crop] *= 0.96
            self.ask[crop] = round(min(max(self.ask[crop], 0.6 * base), 1.8 * base), 2)

    async def on_news(self, content):
        if content.get("event") == "rain" and content.get("location") == self.location:
            self.harvest_factor = content["harvest_factor"]
