"""Agents that misbehave, used to show the control duties of the Coordinator
(message agent, slides 108-110).

* HoardingTrader - a registered wholesale trader that buys far more mango than
  it needs, to create a shortage and resell later at a higher price
  (unethical agent -> warned, then suspended).
* UnknownBuyer   - tries to join without a valid registration token
  (authentication fails -> refused; farmers will not trade with it).
"""

from ..ontology import PROTOCOL_CNP, PROTOCOL_GOVERNANCE
from .base import FruitAgent


class HoardingTrader(FruitAgent):
    role = "trader"

    def __init__(self, name, location, ctx, fruit="mango", kg=1200):
        super().__init__(name, location, ctx)
        self.fruit, self.kg = fruit, kg
        self.suspended = False
        self.bids = []
        self.hoard = 0.0

    def services(self):
        return ["buy-fruit"]

    async def on_phase(self, phase):
        if self.suspended:
            return
        if phase == "day-start":
            await self.df_search([f"sell-{self.fruit}"])
        elif phase == "cfp":
            self.bids = []
            await self.send_acl(self.directory.get(f"sell-{self.fruit}", []), "cfp", PROTOCOL_CNP,
                                {"fruit": self.fruit, "kg": self.kg, "deliver_to": self.location},
                                f"{self.label}-{self.fruit}-D{self.day}")
        elif phase == "award":
            # pays a premium to win every bid (outbids the supermarkets)
            for price, kg, farmer in sorted(self.bids):
                premium = round(price * 1.15, 2)
                await self.send_acl(farmer, "accept-proposal", PROTOCOL_CNP,
                                    {"fruit": self.fruit, "kg": kg, "price": premium,
                                     "deliver_to": self.location},
                                    f"{self.label}-{self.fruit}-D{self.day}")

    async def handle(self, sender, performative, protocol, content, conversation):
        if protocol == PROTOCOL_CNP and performative == "propose":
            self.bids.append((content["price"], content["kg"], sender))
        elif protocol == PROTOCOL_GOVERNANCE and content.get("status") == "suspended":
            self.suspended = True
        elif performative == "inform" and "lorry" in content:
            self.hoard += content["kg"]


class UnknownBuyer(FruitAgent):
    role = "buyer"

    def __init__(self, name, location, ctx):
        super().__init__(name, location, ctx)
        self.token = "NO-TOKEN"   # not issued by the Coordinator

    def services(self):
        return ["buy-fruit"]

    async def on_phase(self, phase):
        if phase == "cfp":
            # tries to buy anyway, directly from a farmer it knows
            await self.send_acl("Farmer-Dambulla", "cfp", PROTOCOL_CNP,
                                {"fruit": "mango", "kg": 300, "deliver_to": self.location},
                                f"{self.label}-mango-D{self.day}")
