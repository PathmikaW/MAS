"""Transporter (lorry) agent: a RESOURCE agent offering transport, and a
MODEL-BASED agent (slide 72): it keeps track of the world (current fuel price,
distances on the road network) before deciding on a price.

Lorries are sub-contractors: a farmer who won a contract sub-contracts the
delivery through a second Contract-Net (slide 130).
"""

import math

from ..ontology import (LORRY_LOAD_KG, PROTOCOL_DELIVERY, PROTOCOL_TRANSPORT,
                        distance_km, lorry_cost_per_km)
from .base import FruitAgent


class Transporter(FruitAgent):
    role = "transporter"

    def __init__(self, name, location, ctx, efficiency=1.0):
        super().__init__(name, location, ctx)
        self.efficiency = efficiency   # cost multiplier (older lorry = higher)

    def services(self):
        return ["transport"]

    def trip_cost(self, origin, dest, kg):
        """Empty run from base to farm + loaded run from farm to shop."""
        km = distance_km(self.location, origin) + distance_km(origin, dest)
        trips = math.ceil(kg / LORRY_LOAD_KG)
        return round(km * lorry_cost_per_km(self.fuel_price) * self.efficiency * trips, 2)

    async def handle(self, sender, performative, protocol, content, conversation):
        if protocol != PROTOCOL_TRANSPORT:
            return
        if performative == "cfp":
            await self.send_acl(sender, "propose", PROTOCOL_TRANSPORT, {
                "order_id": content["order_id"],
                "cost": self.trip_cost(content["from"], content["to"], content["kg"])}, conversation)
        elif performative == "accept-proposal":
            # deliver the fruit and inform the supermarket
            await self.send_acl(content["buyer"], "inform", PROTOCOL_DELIVERY, {
                "fruit": content["fruit"], "kg": content["kg"], "price": content["price"],
                "seller": content["seller"], "lorry": self.label}, conversation)
            await self.send_acl(sender, "inform", PROTOCOL_DELIVERY,
                                {"order_id": content["order_id"], "status": "delivered"}, conversation)
            self.ctx.rec.add(self.day, f"trips:{self.label}", 1)
