"""Environment agent: a SIMPLE REFLEX agent (slide 70).

It represents the environment the other agents are situated in:
  * time  - it broadcasts the phases of each market day
  * nature / economy - IF an event happens (rain, fuel price change)
                       THEN broadcast it as news to every agent.
"""

import asyncio

from spade.behaviour import OneShotBehaviour

from ..ontology import DAY_PHASES, PROTOCOL_MARKET_DAY, PROTOCOL_NEWS
from .base import FruitAgent


class Environment(FruitAgent):
    role = "environment"
    registers = False

    def __init__(self, ctx, days, events):
        super().__init__("Environment", "Colombo", ctx)
        self.days = days
        self.events = events  # {day: [event dict, ...]}

    class Clock(OneShotBehaviour):
        async def run(self):
            env = self.agent
            ctx = env.ctx
            for day in range(1, env.days + 1):
                ctx.space.day, ctx.space.phase = day, "events"
                await ctx.before_day(day)               # platform actions (join / break / leave)
                for event in env.events.get(day, []):  # simple reflex: if event then broadcast
                    await env.broadcast_news(event)
                for phase in DAY_PHASES:
                    ctx.space.phase = phase
                    await env.send_acl(ctx.alive_agents(exclude="Environment"), "inform",
                                       PROTOCOL_MARKET_DAY, {"day": day, "phase": phase})
                    await asyncio.sleep(ctx.phase_time * (2 if phase == "award" else 1))
                ctx.after_day(day)
            ctx.finished.set()

    async def on_start(self):
        self.add_behaviour(self.Clock())

    async def broadcast_news(self, event):
        if event["event"] == "fuel_price":
            self.fuel_price = event["fuel_price"]
            text = f"Fuel price changed to Rs {event['fuel_price']}/L"
        elif event["event"] == "rain":
            text = (f"Rain at {event['location']}: harvest x{event['harvest_factor']} "
                    f"today")
        else:
            return
        self.ctx.space.event(f"NEWS (broadcast): {text}", "news")
        await self.send_acl(self.ctx.alive_agents(exclude="Environment"), "inform",
                            PROTOCOL_NEWS, event)
