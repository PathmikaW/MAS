"""Runs one FruitNet market simulation on the SPADE agent platform.

The SPADE XMPP server is the agent platform: it gives every agent a
name (JID), a location on the network and the communication service.
"""

import asyncio
import atexit
import logging
import os
import socket
import subprocess
import sys
import time
from collections import defaultdict

from .agents.coordinator import Coordinator
from .agents.environment import Environment
from .agents.farmer import Farmer
from .agents.rogue import HoardingTrader, UnknownBuyer
from .agents.supermarket import Supermarket
from .agents.transporter import Transporter
from .message_space import BOLD, DIM, RESET, MessageSpace
from .ontology import FRUITS

# ---------------------------------------------------------------- the world
#               name                  location        crops                  capacity kg/day
FARMERS = [
    ("Farmer-Dambulla",     "Dambulla",     ["mango", "papaya"],      600),
    ("Farmer-Embilipitiya", "Embilipitiya", ["banana", "papaya"],     600),
    ("Farmer-Kurunegala",   "Kurunegala",   ["pineapple", "banana"],  500),
    ("Farmer-Anuradhapura", "Anuradhapura", ["mango", "banana"],      500),
    ("Farmer-Matale",       "Matale",       ["pineapple", "mango"],   400),
]
#               name                   location   daily customer demand (kg)
SUPERMARKETS = [
    ("Supermarket-Colombo", "Colombo", {"mango": 250, "banana": 300, "pineapple": 150, "papaya": 150}),
    ("Supermarket-Kandy",   "Kandy",   {"mango": 120, "banana": 150, "pineapple": 80,  "papaya": 80}),
    ("Supermarket-Galle",   "Galle",   {"mango": 120, "banana": 150, "pineapple": 80,  "papaya": 80}),
    ("Supermarket-Jaffna",  "Jaffna",  {"mango": 100, "banana": 120, "pineapple": 60,  "papaya": 60}),
]
NEW_SUPERMARKET = ("Supermarket-Negombo", "Negombo",
                   {"mango": 100, "banana": 120, "pineapple": 60, "papaya": 60})
#               name               base        cost factor
TRANSPORTERS = [
    ("Lorry-Colombo",    "Colombo",    1.00),
    ("Lorry-Dambulla",   "Dambulla",   1.05),
    ("Lorry-Kurunegala", "Kurunegala", 1.10),
    ("Lorry-Galle",      "Galle",      1.00),
]


# ---------------------------------------------------------------- recording
class Recorder:
    """Collects measurements for the charts (not part of the MAS itself)."""

    def __init__(self):
        self.daily = defaultdict(lambda: defaultdict(float))
        self.trades = []
        self.negotiations = []
        self.prices = {}

    def add(self, day, key, value):
        self.daily[day][key] += value

    def total(self, day, prefix):
        return sum(v for k, v in self.daily[day].items() if k.startswith(prefix))

    def trade(self, day, seller, buyer, fruit, kg, price):
        self.trades.append({"day": day, "seller": seller, "buyer": buyer,
                            "fruit": fruit, "kg": kg, "price": price})

    def negotiation(self, day, conversation, agent, side, rnd, price, action):
        self.negotiations.append({"day": day, "conversation": conversation, "agent": agent,
                                  "side": side, "round": rnd, "price": price, "action": action})

    def market_price(self, day, prices):
        self.prices[day] = prices


class SimContext:
    def __init__(self, label, seed, coordination, phase_time, space, actions):
        self.label = label
        self.seed = seed
        self.coordination = coordination
        self.phase_time = phase_time
        self.space = space
        self.actions = actions          # {day: [action, ...]} platform actions
        self.rec = Recorder()
        self.names = {}                 # jid -> agent name
        self.agents = {}                # name -> agent
        self.finished = asyncio.Event()
        self.print_days = True

    def alive_agents(self, exclude=None):
        return sorted(n for n, a in self.agents.items() if a.is_alive() and n != exclude)

    async def start_agent(self, agent):
        self.agents[agent.label] = agent
        try:
            await asyncio.wait_for(agent.start(auto_register=True), timeout=20)
        except asyncio.TimeoutError:
            raise SystemExit(f"\n{agent.label} could not connect to the SPADE server. "
                             "Close other FruitNet runs and try again.")

    async def before_day(self, day):
        for action in self.actions.get(day, []):
            kind = action[0]
            if kind == "join-supermarket":
                name, location, demand = NEW_SUPERMARKET
                self.space.event(f"A new supermarket opens: {name} asks to join", "join")
                await self.start_agent(Supermarket(name, location, demand, self))
            elif kind == "join-trader":
                self.space.event("Trader-Pettah (wholesale trader) asks to join", "join")
                await self.start_agent(HoardingTrader("Trader-Pettah", "Colombo", self))
            elif kind == "join-unknown":
                self.space.event("Unknown-Buyer tries to join WITHOUT a valid token", "join")
                await self.start_agent(UnknownBuyer("Unknown-Buyer", "Colombo", self))
            elif kind == "break":
                self.space.event(f"{action[1]} BROKE DOWN (agent stopped without notice)", "break")
                await self.agents[action[1]].stop()
            elif kind == "leave":
                self.space.event(f"{action[1]} decides to leave the market", "leave")
                await self.agents[action[1]].deregister()
                await asyncio.sleep(self.phase_time)
                await self.agents[action[1]].stop()
        if self.actions.get(day):
            await asyncio.sleep(self.phase_time * 2)   # let new agents register

    def after_day(self, day):
        if not self.print_days:
            return
        r = self.rec
        prices = r.prices.get(day, {})
        msgs = sum(1 for m in self.space.records if m["day"] == day)
        price_txt = "  ".join(f"{f[:4]} {prices.get(f, 0):6.1f}" for f in FRUITS)
        print(f"{BOLD}Day {day:2d}{RESET} | market price Rs/kg: {price_txt} | "
              f"unmet demand {r.total(day, 'unmet:'):6.0f} kg | "
              f"waste {r.total(day, 'waste:'):5.0f} kg | "
              f"deals {sum(1 for t in r.trades if t['day'] == day):3d} | msgs {msgs}")


# ---------------------------------------------------------------- running
async def run_simulation(label="run", days=10, seed=7, coordination=True, events=None,
                         actions=None, phase_time=0.2, show=None, echo=True, print_days=True,
                         exclude=()):
    space = MessageSpace(label, show=show, echo=echo)
    ctx = SimContext(label, seed, coordination, phase_time, space, actions or {})
    ctx.print_days = print_days and echo

    await ctx.start_agent(Coordinator(ctx))
    agents = [Farmer(n, loc, crops, cap, ctx) for n, loc, crops, cap in FARMERS if n not in exclude]
    agents += [Transporter(n, loc, ctx, eff) for n, loc, eff in TRANSPORTERS if n not in exclude]
    agents += [Supermarket(n, loc, d, ctx) for n, loc, d in SUPERMARKETS if n not in exclude]
    for agent in agents:
        await ctx.start_agent(agent)
    await asyncio.sleep(0.5)  # registration with the Coordinator (DF)

    await ctx.start_agent(Environment(ctx, days, events or {}))
    await ctx.finished.wait()
    await asyncio.sleep(phase_time)
    for agent in list(ctx.agents.values()):
        if agent.is_alive():
            await agent.stop()
    return ctx


# ---------------------------------------------------------------- platform server
PORT_ENV = "FRUITNET_XMPP_PORT"   # shared with scenario processes started by the menu


def _port_open(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def _free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def ensure_server():
    """Start a private SPADE XMPP server (the agent platform) on free ports.

    A server started by this program (e.g. by the menu) is reused through the
    FRUITNET_XMPP_PORT variable. Any other server, such as one left behind by
    an earlier run, is never reused, so it cannot block the agents."""
    port = int(os.environ.get(PORT_ENV, 0))
    if port and _port_open(port):
        return None
    port, server_port = _free_port(), _free_port()
    print(f"{DIM}Starting SPADE XMPP server (agent platform) on localhost:{port} ...{RESET}")
    proc = subprocess.Popen([sys.executable, "-m", "spade.cli", "run", "--memory",
                             "--client_port", str(port), "--server_port", str(server_port)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    atexit.register(proc.terminate)
    for _ in range(60):
        if _port_open(port):
            time.sleep(0.5)
            os.environ[PORT_ENV] = str(port)
            return proc
        time.sleep(0.25)
    proc.terminate()
    raise RuntimeError("SPADE server did not start")


def quiet_logs():
    logging.basicConfig(level=logging.CRITICAL)
    for name in ("spade", "SPADE", "slixmpp", "asyncio", "aiohttp"):
        logging.getLogger(name).setLevel(logging.CRITICAL)
