"""Base class shared by all FruitNet agents.

Agent characteristics visible here:
  * Situatedness  - every agent has a location in Sri Lanka
  * Works for a master - each agent acts for one business (farmer, supermarket ...)
  * Autonomy      - agents react to messages on their own (activate, execute, terminate)
  * Few resources - one small cyclic behaviour per agent
  * Sociability   - all interaction is through FIPA-ACL messages
"""

import json
import os
import random
import zlib

from spade.agent import Agent
from spade.behaviour import CyclicBehaviour
from spade.message import Message

from ..ontology import (INITIAL_FUEL_PRICE, ONTOLOGY_NAME, PROTOCOL_BLACKBOARD,
                        PROTOCOL_DF, PROTOCOL_MARKET_DAY, PROTOCOL_NEWS,
                        PROTOCOL_REQUEST, REGISTRATION_TOKEN)

PASSWORD = "fruitnet"
COORDINATOR = "Coordinator"


def jid_of(name: str) -> str:
    return f"{name.lower()}@localhost"


class FruitAgent(Agent):
    role = "agent"
    registers = True  # does this agent register with the Coordinator (DF)?

    def __init__(self, name: str, location: str, ctx):
        super().__init__(jid_of(name), PASSWORD,
                         port=int(os.environ.get("FRUITNET_XMPP_PORT", 5222)))
        self.label = name
        self.location = location
        self.ctx = ctx
        ctx.names[jid_of(name)] = name
        self.rng = random.Random(ctx.seed * 100003 + zlib.crc32(name.encode()))
        self.day = 0
        self.fuel_price = INITIAL_FUEL_PRICE
        self.registered = False
        self.token = REGISTRATION_TOKEN
        self.directory = {}   # cached results of DF (yellow pages) searches
        self.board = {}       # last copy read from the blackboard

    # ------------------------------------------------------------ behaviour
    class Inbox(CyclicBehaviour):
        """Single cyclic behaviour: receive a message, act on it."""

        async def on_start(self):
            await self.agent.on_start()

        async def run(self):
            msg = await self.receive(timeout=0.5)
            if msg is not None:
                await self.agent.dispatch_message(msg)

    async def setup(self):
        self.inbox = self.Inbox()
        self.add_behaviour(self.inbox)

    async def on_start(self):
        if self.registers:
            await self.register()

    # ------------------------------------------------------------ messaging
    async def send_acl(self, to, performative, protocol, content, conversation=None):
        """Send a FIPA-ACL message (performative + protocol + ontology + content)."""
        receivers = to if isinstance(to, list) else [to]
        if not receivers:
            return
        self.ctx.space.log(self.label, receivers, performative, protocol, content, conversation)
        for receiver in receivers:
            msg = Message(to=jid_of(receiver), body=json.dumps(content))
            msg.set_metadata("performative", performative)
            msg.set_metadata("protocol", protocol)
            msg.set_metadata("ontology", ONTOLOGY_NAME)
            msg.set_metadata("language", "json")
            if conversation:
                msg.thread = conversation
            await self.inbox.send(msg)

    async def dispatch_message(self, msg):
        performative = msg.get_metadata("performative")
        protocol = msg.get_metadata("protocol")
        content = json.loads(msg.body or "{}")
        sender = self.ctx.names.get(str(msg.sender).split("/")[0], str(msg.sender))

        if protocol == PROTOCOL_MARKET_DAY:
            self.day = content["day"]
            await self.on_phase(content["phase"])
        elif protocol == PROTOCOL_NEWS:
            if "fuel_price" in content:
                self.fuel_price = content["fuel_price"]
            await self.on_news(content)
        elif protocol == PROTOCOL_REQUEST and sender == COORDINATOR and \
                content.get("action") == "register":
            self.registered = performative == "agree"
        elif protocol == PROTOCOL_DF and performative == "inform":
            self.directory.update(content["results"])
        elif protocol == PROTOCOL_BLACKBOARD and performative == "inform" and "board" in content:
            self.board = content["board"]
        else:
            await self.handle(sender, performative, protocol, content, msg.thread)

    # ------------------------------------------------------------ platform services
    async def register(self):
        await self.send_acl(COORDINATOR, "request", PROTOCOL_REQUEST, {
            "action": "register", "role": self.role, "location": self.location,
            "services": self.services(), "token": self.token, **self.profile()})

    async def deregister(self):
        await self.send_acl(COORDINATOR, "request", PROTOCOL_REQUEST, {"action": "deregister"})

    async def df_search(self, services):
        """Ask the Directory Facilitator (yellow pages) who offers these services."""
        await self.send_acl(COORDINATOR, "query-ref", PROTOCOL_DF, {"services": services})

    async def read_blackboard(self):
        await self.send_acl(COORDINATOR, "query-ref", PROTOCOL_BLACKBOARD, {"read": "board"})

    async def post_blackboard(self, key, value):
        await self.send_acl(COORDINATOR, "inform", PROTOCOL_BLACKBOARD, {"post": key, key: value})

    # ------------------------------------------------------------ to override
    def services(self):
        return []

    def profile(self):
        return {}

    async def on_phase(self, phase):
        pass

    async def on_news(self, content):
        pass

    async def handle(self, sender, performative, protocol, content, conversation):
        pass


# ---------------------------------------------------------------- stock helpers
def stock_total(batches):
    return sum(kg for kg, _age in batches)


def take_from_stock(batches, kg):
    """Remove kg from stock, oldest batch first (FIFO). Returns kg actually taken."""
    taken = 0.0
    while batches and taken < kg:
        batch = batches[0]
        use = min(batch[0], kg - taken)
        batch[0] -= use
        taken += use
        if batch[0] <= 1e-9:
            batches.pop(0)
    return taken


def age_stock(batches, shelf_life):
    """Age every batch by one day; return kg that spoiled (waste)."""
    spoiled = 0.0
    for batch in batches:
        batch[1] += 1
    for batch in [b for b in batches if b[1] > shelf_life]:
        spoiled += batch[0]
        batches.remove(batch)
    return spoiled
