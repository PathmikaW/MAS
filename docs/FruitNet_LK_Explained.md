# FruitNet LK — What We Built, Explained

A study guide: what the system is, how it works, why each MAS feature appears, and where to find it
in the code.

---

## 1. The system in one paragraph

FruitNet LK is a **multi-agent system** that models how fruit gets from farmers to supermarkets in
Sri Lanka:
- Each business is a separate **software agent**: 5 farmers, 4 supermarkets and 4 lorries. A
  **Coordinator** (the message agent) and an **Environment** agent (time and nature) complete the
  set.
- The agents run on the **SPADE** framework and talk **only by FIPA-ACL messages**. Nobody calls
  another agent's code.
- Every simulated day, the supermarkets sell to customers and buy new stock from farmers through a
  **Contract-Net** and **negotiation**. Farmers hire lorries to deliver, and the Coordinator keeps
  the market coordinated and fair.
- We then change the environment (rain, a breakdown, a new shop, a dishonest trader) and watch how
  the agents react. That is how the MAS features are shown.

---

## 2. The building blocks

### 2.1 SPADE and the agent platform
- **SPADE** is a Python framework for agents. Each agent is a Python object with **behaviours**: the
  code it runs on its own.
- Agents connect to an **XMPP server**, the agent platform. The server gives each agent a unique
  name such as `farmer-dambulla@localhost`, and delivers its messages. This matches the lecture's
  platform services (slide 77): naming, location and communication.
- Our program starts the server automatically (`spade run --memory`). That's in `simulation.py`,
  function `ensure_server`.
- Each of our agents has **one cyclic behaviour** (`Inbox` in `agents/base.py`): wait for a message,
  then act on it. That keeps agents small, as in the lecture (agents consume few resources).

### 2.2 FIPA-ACL messages
Every message has:
- a **performative**, i.e. the speech act: `cfp`, `propose`, `accept-proposal`, `reject-proposal`,
  `refuse`, `inform`, `failure`, `request`, `agree`, `query-ref`;
- a **protocol**, i.e. which conversation it belongs to (Contract-Net, negotiation, df-search, …);
- an **ontology** (`fruitnet-ontology`), a **language** (`json`) and a **conversation id**
  (the thread);
- a **content**: the actual message, written as JSON.

They are all created in one place: `FruitAgent.send_acl()` in `agents/base.py`.

### 2.3 Message Space
Every message sent goes through `send_acl`, which records it in the **Message Space**
(`message_space.py`). The record has the day, the phase, sender, receiver, performative, protocol,
communication mode and content. These are the lecture's (i) message, (ii) to whom, (iii) when and
(iv) in which way (slide 120). This is what you see printed during a demo.

### 2.4 Ontology
- **Common ontology** (`ontology.py`), known by everyone:
  - fruits with their base price and shelf life;
  - 10 towns with coordinates, and distances computed from them;
  - the lorry cost model;
  - the market rules (600 kg limit, registration token);
  - the list of protocols and day phases.
- **Personal ontology**: the private knowledge inside each agent (stock, budget, trust …). See
  section 3.
- The diagram is `docs/figures/ontology.png`.

### 2.5 Architecture
This is the **Request / Resource / Message agent** architecture (slide 108):
- Request agents (supermarkets) and resource agents (farmers, lorries) communicate **directly**
  (peer-to-peer).
- The message agent (Coordinator) is in the middle for the jobs only it should do: registration,
  the DF, the blackboard, quotas and rules.
- Decentralised trading plus central oversight makes it **hybrid** (slide 133).

---

## 3. The agents

| Agent | File | Lecture type | Knows (personal ontology) | Does |
|---|---|---|---|---|
| **Farmer** ×5 | `agents/farmer.py` | Resource agent, **utility-based** | crops, capacity, stock batches (kg + age), asking price, blacklist | harvests, answers `cfp`s, negotiates, sells to the best price first, hires lorries, adapts its price |
| **Supermarket** ×4 | `agents/supermarket.py` | Request agent, **goal-based** | daily demand, stock, target stock, target/max price, trust in each farmer | sells to customers, posts needs, runs Contract-Net as manager, negotiates, learns trust |
| **Lorry** ×4 | `agents/transporter.py` | Resource agent, **model-based** | base town, cost factor, current fuel price | bids for delivery jobs, delivers |
| **Coordinator** | `agents/coordinator.py` | **Message agent** | DF, blackboard, suspended/warned agents | registers and authenticates agents, answers DF and blackboard queries, sends harvest quotas, publishes the market price, enforces rules |
| **Environment** | `agents/environment.py` | **Simple reflex** | event schedule | broadcasts each phase of the day; IF an event happens THEN broadcasts it as news |
| Supermarket-Negombo | `supermarket.py` | Request agent | — | joins on Day 4 (extensibility demo) |
| Trader-Pettah | `agents/rogue.py` | — | — | hoards mango (governance demo) |
| Unknown-Buyer | `agents/rogue.py` | — | — | has no token (authentication demo) |

**Why these agent types (slides 69–74):**
- **Simple reflex (Environment):** just if-then rules.
- **Model-based (Lorry):** keeps a model of the world (fuel price, distances) and uses it to price a
  trip.
- **Goal-based (Supermarket):** its goal is "shelves stocked (1.5 × daily demand) within budget",
  and every decision serves that goal.
- **Utility-based (Farmer):** it weighs how worthwhile an action is. An old batch of fruit lowers
  its reservation price, because a lower price is better than spoiled fruit.

---

## 4. One market day, step by step

The Environment broadcasts 8 phases. Each one lasts 0.2 seconds; the award phase lasts 0.4 s. The
example numbers are real, from Day 1 of the `communication` scenario (Supermarket-Colombo buying
mango).

| Phase | What happens | Example |
|---|---|---|
| **day-start** | Customers buy from supermarkets (demand ±10%). Stock ages and spoiled fruit is thrown away. Supermarkets post their **needs** on the blackboard (target stock − current stock). Farmers post their **stock**. Everyone does a **DF search**. | Colombo needs 375 kg mango (target 1.5 × 250 = 375). DF answer: mango sellers are Anuradhapura, Dambulla, Matale. |
| **plan** | The Coordinator adds up the needs, subtracts the farm stock and sends each farmer a **harvest quota** (`request`). Farmers reply `agree`. | — |
| **harvest** | Farmers harvest their quota. (Without coordination, each farmer instead harvests its full capacity of the crop with the best market price.) | — |
| **cfp** | Each supermarket sends a `cfp` for each fruit it needs to all sellers from the DF. Farmers reply `propose` (kg + delivered price = asking price + transport estimate) or `refuse` (no stock / not a registered buyer). | Dambulla proposes 328 kg at Rs 233.30; Matale 154 kg at 230.06; Anuradhapura refuses (no mango stock). |
| **award** | The supermarket ranks bids by price, adjusted by trust. Bids up to its **target price** get `accept-proposal`. Bids above target are **negotiated**. Bids it doesn't need get `reject-proposal`. | Target for mango = 220 + 12 = Rs 232. Matale (230.06) is accepted directly. Dambulla (233.30) is negotiated: Colombo offers 232.00, Dambulla holds 233.30, Colombo's next offer limit is ~241, so it accepts 233.30. |
| **allocate** | Each farmer sorts the orders it received by price (highest first), confirms what it can (`inform`) and sends `failure` for the rest. It reports each deal to the Coordinator and **sub-contracts** transport with a `cfp` to the lorries. | Dambulla confirms only 156.1 kg ("partially confirmed"). Matale sends `failure` ("sold out"), because other buyers paid more. |
| **transport** | The farmer accepts the cheapest lorry bid. The lorry delivers and `inform`s the supermarket, which adds the stock and raises its trust in that farmer. | Lorry-Dambulla delivers 156.1 kg mango to Colombo. |
| **day-end** | The Coordinator publishes the **market price** (the kg-weighted average of the day's deal prices) and checks the anti-hoarding rule. Farmers adapt their asking prices. | — |

---

## 5. How each MAS feature arises

### Communication (slides 83–88, 120–121)
- **Speech acts:** 10 performatives, each with a meaning.
- **Peer-to-peer:** a supermarket and a farmer bargaining.
- **Broadcasting:** the Environment sends phases and news to everyone at once (`=>> ALL(n)`).
- **Blackboard:** the Coordinator keeps a shared board. Agents `inform` it to post (needs, stock)
  and `query-ref` it to read (market prices, fuel price).
- **Code:** `base.py` (`send_acl`, `post_blackboard`, `read_blackboard`, `df_search`).

### Coordination by contracting: Contract-Net (slide 130)
- The supermarket is the **manager**: `cfp` → farmers' `propose`/`refuse` → `accept-proposal` /
  `reject-proposal` → the contractor's `inform`/`failure`.
- The farmer, as contractor, **sub-contracts** transport by running a second Contract-Net with the
  lorries.
- **Trust** (slide 130, "Trust can be an issue"): if a farmer confirms less than it promised, the
  supermarket's trust in it falls (−0.3 × shortfall). Each delivery raises it (+0.02). Low trust
  makes that farmer's bids look up to 25% more expensive.
- **Code:** `supermarket.py` (`call_for_proposals`, `award_contracts`), `farmer.py` (`on_cfp`,
  `allocate_orders`, `choose_transport`), `transporter.py`.

### Negotiation: constraint relaxation (slide 131)
Up to 3 rounds. In each round, both sides move:
- **Supermarket:** offers from its target price towards its maximum price (target × 1.12), a third
  of the way each round.
- **Farmer:** first holds its quoted price, then drops a third of the way towards its **reservation
  price** each round. The reservation price is `ask × (0.92 − 0.08 × urgency) + transport`, where
  urgency = age of its oldest fruit ÷ shelf life. Older fruit means it gives way faster (utility).
- **Deal:** when the offer reaches the farmer's ask, or the farmer's counter falls within the
  supermarket's next offer. If nobody meets the other after round 3, it's `reject-proposal`.
- **Code:** `supermarket.py` (`offer`, `start_negotiation`, `on_negotiation`), `farmer.py`
  (`on_counter_offer`, `reservation_price`).

### Organisational coordination (slides 126–129)
- The Coordinator is above the farmers in a hierarchy and tells them what to harvest.
- It uses the needs and stock posted on the blackboard. Fruits with fewer growers are planned
  first, and each fruit is split between its growers in proportion to their spare capacity.
- Without it, each farmer acts selfishly (harvests only its best-priced crop), which leads to a
  mango glut and no bananas.
- **Code:** `coordinator.py` (`send_harvest_quotas`), `farmer.py` (`harvest`).

### Butterfly effect (slides 14, 132)
Why can 18 kg less fruit change Jaffna's deliveries?
1. Embilipitiya has less to sell, so one buyer's order is cut, and that buyer's **trust** in
   Embilipitiya drops.
2. Next day that buyer prefers another farmer and takes that farmer's stock, so **another** buyer
   is cut, and its trust drops too.
3. Farmers who turned buyers away **raise their price** (+6%); farmers with leftovers lower it
   (−4%). The **Coordinator's quotas** change because needs and stock changed.
4. Each of these is a **threshold** (sold out or not, bid accepted or not), so the effects don't
   fade away. They spread through the network: **non-linearity + interconnection**.

**Code:** nothing special. It comes from the normal rules. The scenario only compares two runs
(`scenarios.py`, `butterfly`).

### Emergent properties (slides 14, 20)
- **Market price:** the Coordinator only *averages* the prices other agents agreed. No agent
  chooses it.
- **Supplier network:** no agent plans who buys from whom; it comes from price, distance and trust.

### Self-organisation, resilience, robustness (slides 12, 15, 100–102)
- **A lorry stops** (agent killed). It is still in the DF, so it receives `cfp`s, but it never bids,
  so farmers pick other lorries automatically.
- **A farmer leaves** (deregisters). It disappears from DF searches and from the Coordinator's
  quota plan, and the other farmers' quotas grow.
- No central part has to "repair" anything: complex, not complicated.

### Extensibility and authentication (slides 102, 108–110)
- A new supermarket is simply started while the system runs. It registers with its token, gets
  `agree`, searches the DF and starts trading.
- An agent without the token gets `refuse`. Because it is not in the DF as a buyer, farmers refuse
  its `cfp`s.
- **Code:** `coordinator.py` (`on_register`), `farmer.py` (`on_cfp` checks the DF list of buyers).

### Message agent control: suspending an unethical agent (slides 108–110)
- Farmers send a **deal report** for every sale. At day-end the Coordinator adds up each buyer's
  kg per fruit.
- More than 600 kg → first a **warning**; a second time → **suspended**: removed from the DF and a
  blacklist broadcast to the farmers, who then refuse it.
- **Code:** `coordinator.py` (`check_market_rules`), `rogue.py` (`HoardingTrader`).

---

## 6. Numbers worth remembering

| Item | Value |
|---|---|
| Agents | 5 farmers, 4 supermarkets, 4 lorries, Coordinator, Environment (+3 that join in demos) |
| Fruits | mango Rs 220 (6 days), banana 120 (5), pineapple 170 (8), papaya 130 (4): base farm price (shelf life) |
| Supermarket target stock | 1.5 × daily demand |
| Target / max price | base + 12 / target × 1.12 |
| Lorry cost | (km base→farm + km farm→shop) × (fuel ÷ 7 + 55) × cost factor, per 1,500 kg load |
| Anti-hoarding rule | max 600 kg of one fruit per buyer per day |
| Seed | 7 (all runs repeatable) |
| Messages | ~350 per day; 1,064 in the 3-day communication demo |

---

## 7. Code map

```
fruitnet/
  ontology.py         common ontology (fruits, towns, distances, cost model, rules, protocols, phases)
  message_space.py    records and prints every message
  agents/base.py      FruitAgent: Inbox behaviour, send_acl, DF search, blackboard, registration
  agents/coordinator.py  message agent: DF, blackboard, quotas, market price, rules
  agents/farmer.py    resource agent (utility-based)
  agents/supermarket.py  request agent (goal-based), Contract-Net manager, negotiation, trust
  agents/transporter.py  lorry (model-based), sub-contractor
  agents/environment.py  simple reflex: phases + news
  agents/rogue.py     hoarding trader, unknown buyer
  simulation.py       the world (who/where), starts agents, runs days, starts SPADE server
  scenarios.py        the 7 demonstrations
  charts.py           charts
  __main__.py         menu and commands
```

---

## 8. Likely viva questions

**Why SPADE?**
It is one of the frameworks in the lecture list, it is Python, and its messages carry FIPA-ACL
performatives (speech acts). The XMPP server gives naming, location and communication, which are
platform services.

**What did you add on top of SPADE?**
The DF, blackboard, Contract-Net, negotiation, registration/authentication and the Message Space.
SPADE only gives agents, behaviours and messaging.

**Which architecture?**
Request/Resource/Message agents (slide 108). Supermarkets are request agents, farmers and lorries
are resource agents, and the Coordinator is the message agent. Request and resource agents talk
directly; the Coordinator handles registration, DF, blackboard, quotas and rules. It is hybrid
(slide 133).

**Where is the ontology?**
The common ontology is in `ontology.py`. Personal ontologies are inside each agent. See the diagram
(`docs/figures/ontology.png`).

**Who controls time? Isn't that centralised?**
The Environment agent represents the environment: time, weather and fuel price. Agents are
*situated* in it. It only announces the phase; every decision (bidding, negotiating, selling,
hiring) is made by the agents themselves, peer-to-peer.

**Is the butterfly effect programmed?**
No. The rain only reduces one farm's harvest. Everything after that comes from the normal rules:
trust learning, price adaptation, selling to the best price first, and quotas.

**Is the market price programmed?**
No. The Coordinator only averages prices that other agents agreed on.

**Why is demand still ~12% unmet even with coordination?**
Supermarkets compete for the cheapest stock (self-interested agents), and farmers sell to the
highest price first, so some orders are cut. That's realistic, and it is what lets a small
disturbance spread.

**Why does demand met go slightly up (89.0%) when agents fail?**
The system is sensitive (the butterfly effect), so any change moves the result a little in either
direction. The point is that it keeps working, not that failures help.

**Why is Lorry-Colombo never used?**
It is based in Colombo, so for every job it must first drive empty to the farm. Its bids are always
the most expensive, so the Contract-Net never selects it.

**Is this a mobile agent system?**
No. Our agents stay on their platform and communicate by messages. Mobile agents move their code
and state to other hosts to use resources there (slides 161–169).

**Cooperative or self-interested MAS?**
Both (slide 96). Farmers and supermarkets are self-interested: they compete on price. The
Coordinator works for the common goal (no waste, no shortage).

---

## 9. Limitations (be honest if asked)

- Time is simulated (about 2 s per market day). Prices, demand and distances are approximate.
- All agents run on one computer, although SPADE would allow separate machines.
- One Coordinator: if it stopped, new agents could not register and there would be no quotas. By
  design, existing agents would keep their last DF lists and go on trading without coordination
  (like the "without coordination" run). This case is not one of the demos.
