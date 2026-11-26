# FruitNet LK
## A Multi-Agent System for Distributing Fruits from Farmers to Supermarkets in Sri Lanka

**IT6415 – Software Agents and Swarm Intelligence** | MSc in Artificial Intelligence (B18)

**Name:** Weerarathna T.M.P.  |  **Index No:** 258843A

---

## 1. Topic

Fruit reaches Sri Lankan supermarkets from farmers in Dambulla, Embilipitiya, Kurunegala,
Anuradhapura and Matale, and is carried by lorries to shops in Colombo, Kandy, Galle and Jaffna.
This is a **complex system**: it has *many entities* (farmers, supermarkets, lorries), it is
*dynamic* (harvests, prices and demand change every day), *interconnected* (every order links a
farm, a lorry and a shop), *distributed* (spread across the island) and *uncertain* (rain, fuel
prices, breakdowns). Such a system cannot be modelled well with a classical program, but it can be
modelled with agents.

I selected the first suggestion given for the assignment: *"Distribution of fruits from farmers to
different supermarkets in the country – farmers, collection points, supermarkets, transportation"*.
The aim of the system is to **demonstrate the features of a Multi-Agent System**.

## 2. Selected framework: SPADE

**SPADE** (Smart Python Agent Development Environment, version 4.1) is one of the agent frameworks
discussed in the lectures, and it is used together with FIPA standards.

| Lecture concept | How SPADE provides it |
|---|---|
| Agent platform: naming, location, communication services | An XMPP server. Every agent has a unique name (e.g. `farmer-dambulla@localhost`) |
| Agent = architecture + program | `Agent` class + **behaviours** (`CyclicBehaviour`, `OneShotBehaviour`) |
| FIPA-ACL, speech act theory | Messages carry FIPA metadata: **performative**, protocol, ontology, language, conversation-id |
| Autonomy: activate, execute, terminate | Agents start, run their behaviours on their own and can be stopped at any time |

SPADE does **not** provide a Directory Facilitator, a blackboard, the Contract-Net Protocol or
negotiation. I implemented these myself on top of SPADE messages, following the FIPA ideas from
the lectures.

## 3. System design

### 3.1 Architecture – Request / Resource / Message agents

I used the **Request/Resource/Message agent architecture**. Request agents (supermarkets) and
resource agents (farmers, lorries) talk **directly** (peer-to-peer). The **Message agent**
(Coordinator) sits in between to keep the communication healthy. This makes it a **hybrid**
architecture: decentralised trading, with coordinator oversight.

| Agent | Count | Role | Agent program | Personal ontology |
|---|---|---|---|---|
| Farmer (Dambulla, Embilipitiya, Kurunegala, Anuradhapura, Matale) | 5 | Resource | **Utility-based**: trades price against spoilage | crops, capacity, stock, asking price |
| Supermarket (Colombo, Kandy, Galle, Jaffna) | 4 | Request | **Goal-based**: keep shelves stocked within budget; learns trust | demand, stock, budget, trust in farmers |
| Lorry (Colombo, Dambulla, Kurunegala, Galle) | 4 | Resource (sub-contractor) | **Model-based**: tracks fuel price and distances | base town, cost factor |
| Coordinator | 1 | **Message agent** | Model-based | DF, blackboard, rules |
| Environment | 1 | Market-day clock, weather and fuel news | **Simple reflex** (if event then broadcast) | event schedule |

The **Coordinator** does the message agent duties from the lectures:
- initialise agents and manage their profiles: registration and a **Directory Facilitator (DF)**,
  i.e. yellow pages;
- **authenticate** agents that want to join (registration token);
- keep a **blackboard** with market prices and fuel price;
- give **harvest quotas** to farmers (organisational coordination);
- **warn and suspend unethical agents** (anti-hoarding rule).

### 3.2 Ontology
- **Common ontology** (shared by all agents): fruit types (mango, banana, pineapple, papaya) with
  price and shelf life, ten Sri Lankan towns with their distances, the lorry cost model, and the
  market rules (maximum 600 kg of one fruit per buyer per day; registration token).
- **Personal ontology** (inside each agent): see the table above.

Agents are kept small and separate from the ontology.

The ontology is drawn below as a network. Each node is an entity with its attributes, and each
link is a relation between entities. Blue nodes belong to the common ontology; orange nodes are
agents, each holding its personal ontology.

![Ontology](figures/ontology.png)

### 3.3 One market day
The Environment agent broadcasts the phases of each day. In each phase the agents act on their own:

| Phase | What happens | Performatives |
|---|---|---|
| day-start | customers buy; supermarkets post needs on the blackboard; farmers post stock; DF searches | `inform`, `query-ref` |
| plan | Coordinator sends harvest quotas to farmers | `request` → `agree` |
| harvest | farmers harvest (by quota, or selfishly when there is no coordination) | — |
| cfp | supermarkets advertise their needs to the farmers found in the DF (Contract-Net) | `cfp` → `propose` / `refuse` |
| award | supermarkets select bids; bids above budget are negotiated | `accept-proposal`, `reject-proposal`, `propose` |
| allocate | farmers confirm orders (best price first) and sub-contract transport to lorries | `inform`, `failure`, `cfp` |
| transport | farmers choose the cheapest lorry; lorries deliver | `accept-proposal`, `inform` |
| day-end | Coordinator publishes the market price and checks the rules | `inform` |

## 4. MAS features demonstrated

Each feature has its own scenario (`python -m fruitnet` opens a menu). Every scenario prints the
**Message Space**, a list of every message with the four things that matter in communication:
(i) the message, (ii) to whom, (iii) at what time, (iv) in which way. It also saves charts as
evidence. The runs use a fixed random seed, so the results are the same every time.

### Feature 1 – Communication (FIPA-ACL)
All interaction is through FIPA-ACL messages based on **speech act theory**. **10 performatives**
are used: `cfp`, `propose`, `accept-proposal`, `reject-proposal`, `refuse`, `inform`, `failure`,
`request`, `agree`, `query-ref`. All **three ways of sending a message** are used:
- **Peer-to-peer**: supermarket ↔ farmer bids and negotiation;
- **Broadcasting**: the Environment announces market phases and news such as a fuel price change;
- **Blackboard**: supermarkets post their needs and farmers post their stock; everyone reads the
  market prices.

*Result:* 1,064 messages in 3 days (846 peer-to-peer, 161 broadcast, 57 blackboard).

![Communication](figures/communication.png)

### Feature 2 – Coordination by contracting (Contract-Net Protocol)
The supermarket is the **manager**. It advertises the job (`cfp`), farmers submit bids
(`propose`), and the manager selects contractors (`accept-proposal`) and rejects the others. The
winning farmer becomes a **contractor** and **sub-contracts** the transport to lorries with a
second Contract-Net.

### Feature 3 – Negotiation (constraint relaxation)
When a bid is above the supermarket's target price, the two agents bargain. The supermarket raises
its offer step by step towards its maximum budget. The farmer lowers its asking price towards its
reservation price, and lowers it faster when its fruit is close to spoiling (utility). Both sides
**relax their constraints** until they reach a consensus.

*Result:* 32 negotiations in 3 days, all ending in agreement.

![Negotiation](figures/negotiation.png)

### Feature 4 – Coordination: with vs without the Coordinator ("morning party")
Two 10-day runs with the same agents:
- **Without coordination**, every farmer selfishly harvests the crop with the best market price.
  Too much mango is brought, so its price falls and fruit spoils, while at first nobody brings
  bananas.
- **With coordination**, the Coordinator reads the needs on the blackboard and sends each farmer a
  quota (organisational coordination).

| | Unmet customer demand | Wasted fruit |
|---|---|---|
| Without coordination | 4,657 kg (22.8%) | 1,337 kg |
| With coordination | 2,527 kg (12.4%) | 0 kg |

Coordination **prevents chaos** and **satisfies global constraints**. The same agents achieve more
as a team: **(1+1) > 2**.

![Coordination](figures/coordination.png)

### Feature 5 – Butterfly effect
*"A small disturbance in one location may cause large changes at a remote location."*

Two 15-day runs are identical except for one thing: in Run B, light rain at **Embilipitiya** on
Day 2 reduces that farm's harvest by 5% for one day. That is only **18 kg** of fruit.
- The change spreads: Embilipitiya sells out earlier, so some orders fail. Supermarkets lower their
  trust in that farmer and switch suppliers, other farmers sell out, prices adapt, and the
  Coordinator's quotas change.
- By Day 5 every supermarket behaves differently, including **Jaffna, at the other end of the
  island, which never buys from Embilipitiya**.
- Over 15 days, daily deliveries differ by 465 kg (Colombo), 1,231 kg (Kandy), 377 kg (Galle) and
  574 kg (Jaffna).

The effect comes from **communication** (failed orders), **coordination** (new quotas) and
**negotiation** (new prices). The trust learning makes it non-linear.

![Butterfly effect](figures/butterfly.png)

### Feature 6 – Emergent properties
- **Market price.** No agent decides it. Each farmer only knows its own stock and each supermarket
  only its own budget. The price on the blackboard is the average of the prices agreed in hundreds
  of negotiations, and it settles over time.
- **Supplier network.** No agent plans who supplies whom. Stable relationships, such as
  Embilipitiya → Colombo, emerge from price, distance and trust.

![Market price](figures/market_price.png)
![Supplier network](figures/supplier_network.png)

### Feature 7 – Self-organisation, resilience and robustness
A complex system (unlike a complicated one) keeps working when parts are removed.
- On Day 4, **Lorry-Dambulla breaks down** without notice. It still receives transport `cfp`s but
  never bids, so farmers choose other lorries and Lorry-Kurunegala takes over most deliveries.
- On Day 7, **Farmer-Anuradhapura leaves** the market and is removed from the DF. The Coordinator
  redistributes its quota to the remaining four farmers.

Customer demand met was 87.2% in the normal run and 89.0% with these failures. There is **no
single point of failure**.

![Resilience](figures/service_level.png)

### Feature 8 – Extensibility and authentication
Agents are loosely coupled, so agents can be added while the system is running.
- On Day 3, an **Unknown-Buyer** without a valid token is **refused** by the Coordinator, and
  farmers refuse its `cfp`s.
- On Day 4, **Supermarket-Negombo** opens, registers, finds farmers through the DF and receives
  deliveries the **same day**. No other agent was changed or restarted.

### Feature 9 – Message agent suspends an unethical agent
On Day 3 a wholesale trader (**Trader-Pettah**) joins and outbids supermarkets to buy far more
mango than it needs (hoarding). The Coordinator watches the deal reports:
- On Day 3 it sends a **warning**: 833 kg bought against a limit of 600 kg.
- On Day 4 it **suspends** the trader, removes it from the DF and tells all farmers not to trade
  with it.

The mango shortage at the supermarkets disappears.

![Governance](figures/mango_shortage.png)

## 5. Summary

| MAS feature (lecture term) | Shown in |
|---|---|
| Communication: FIPA-ACL, speech acts, peer-to-peer / broadcast / blackboard | Feature 1 |
| Coordination: contracting (Contract-Net), sub-contracting | Feature 2 |
| Negotiation: constraint relaxation, consensus | Feature 3 |
| Coordination: organisational, prevent chaos, global constraints, (1+1)>2 | Feature 4 |
| Butterfly effect | Feature 5 |
| Emergent properties | Feature 6 |
| Self-organisation, adaptation, resilience, no single point of failure | Feature 7 |
| Extensibility, authentication | Feature 8 |
| Message agent: suspend unethical agents | Feature 9 |
| Agent programs: simple reflex, model-based, goal-based, utility-based | Section 3.1 |

**Limitations.** Time is simulated (one market day takes about two seconds). Prices and distances
are approximate. All agents run on one computer, although SPADE would allow them to run on
different machines.

## 6. How to run

```bash
python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m fruitnet            # menu to demonstrate each feature
```
