# IT6415 Assignment — Final Plan
## "FruitNet LK": A Multi-Agent System for Distributing Fruits from Farmers to Supermarkets in Sri Lanka

> Based strictly on lecture slides (Prof. Asoka Karunananda, IT6415, MSc AI B18, 2026).
> Slide numbers in brackets refer to the lecture PDF.

---

## 1. Assignment requirement (slides 90–91)

- "Do a similar **local solution** for your Assignment"
- "The first step is to **study one framework carefully**"
- "The assignment should **show MAS features**" ← main marking target
- Chosen suggestion (slide 91): *"Distribution of fruits from farmers to different supermarkets in the country — farmers, collection points, supermarkets, transportation, customers, bankers, hotels, warehouses, freezers"*

Guiding principle (slide 119): butterfly effect, emergent properties, self-organisation and adaptation are **results of THREE essential features: Communication, Coordination, Negotiation**. The demo therefore shows the three essentials first, then the features that come from them.

---

## 2. Framework decision

| Item | Choice | Lecture link |
|---|---|---|
| Framework | **SPADE** (Smart Python Agent Development Environment) | Listed on slide 79; FIPA-embedded on slide 84 |
| Language | Python 3.11+ | — |
| Messaging | XMPP; messages carry **FIPA-ACL performatives** in metadata | FIPA-ACL, speech act theory (slides 83, 88, 120) |
| Agent behaviours | `CyclicBehaviour`, `OneShotBehaviour`, `PeriodicBehaviour`, `FSMBehaviour` | Activate → execute → terminate (slide 35) |
| Platform server | SPADE's built-in XMPP server (`spade run`) | Agent platform: naming, location, communication services (slide 77) |
| Visualisation | Streamlit + Plotly dashboard (Sri Lanka map, Message Space, charts) | "We can build a **message space** to display all message passing" (slide 108) |
| Reproducibility | Fixed random seed + scenario config files | Needed to prove the butterfly effect (same run, tiny change) |

SPADE does not ship a Directory Facilitator or Contract-Net out of the box. We implement them as agents and protocols ourselves, following FIPA (slides 83–84). That also shows we **studied the framework carefully**.

---

## 3. System design

### 3.1 Architecture: Request / Resource / Message agents (slide 108) on a Hybrid topology (slide 133)

```
             ┌──────────────────────── Coordinator (Message Agent) ───────────────────────┐
             │  common ontology · Message Space · authenticate · suspend/terminate ·     │
             │  rewards · broadcasts · market price blackboard                            │
             └───────────▲──────────────────────────▲──────────────────────────▲─────────┘
                         │ (oversight)              │                          │
  REQUEST AGENTS         │        DF (yellow pages) │        RESOURCE AGENTS   │
  Supermarket ×4  ◄──── peer-to-peer CNP / negotiation ────►  Farmer ×6        │
  Hotel ×1                                                   CollectionPoint ×2 (cold storage)
                                                             Transporter ×5
                         Environment agent ── broadcasts events (weather, landslide, fuel price)
```

- Request and resource agents talk **directly** (peer-to-peer). The Coordinator **oversees** them, which makes this a **Hybrid** architecture (slide 133).
- "Despite MAS work in decentralized manner MAS solutions still need coordinator agent to ensure overall functionality" (slide 100).

### 3.2 Agents

| Agent | Count | Role (slide 108) | Agent program (slides 69–74) | Flavour (slide 96) | Personal ontology |
|---|---|---|---|---|---|
| **Farmer** (Dambulla, Anuradhapura, Embilipitiya, Kurunegala, Matale, Malwana) | 6 | Resource | **Utility-based**: trades off price against spoilage | Self-interested (SMAS) | Crop, stock kg, harvest day, shelf life, minimum price |
| **CollectionPoint** (Dambulla DEC, Meegoda DEC) | 2 | Resource / intermediary | **Model-based**: tracks stock and freezer capacity | Cooperative | Cold-storage capacity, stock by fruit, spoilage rate |
| **Transporter** (lorries) | 5 | Resource (service) | **Model-based**: tracks road status and fuel price | Cooperative with each other (load sharing, CMAS) | Capacity, location, cost/km, route knowledge |
| **Supermarket** (Colombo, Kandy, Galle, Jaffna\*) | 4 | Request | **Goal-based**: keep stock ≥ threshold within budget | Self-interested | Demand per fruit, budget, stock, supplier trust scores |
| **Hotel** (Negombo) | 1 | Request | Goal-based | Self-interested | Bulk demand, quality grade |
| **Environment** | 1 | Event source | **Simple reflex**: *if* event *then* broadcast | — | Event schedule |
| **DF** (Directory Facilitator) | 1 | Platform service | — | — | Service registry |
| **Coordinator** | 1 | **Message agent** | Model-based | — | Common ontology, Message Space, agent registry |

\* Jaffna supermarket joins **during** the run to demonstrate extensibility.

### 3.3 Ontology (slides 111–113)

- **Common ontology** (owned by the Coordinator): fruits (mango, banana, papaya, pineapple, rambutan, avocado), grades (A/B/C), unit (kg), locations and districts, road network and distances (A1, A6, A9, A2…), fuel price, the market price blackboard.
- **Personal ontology** (owned by each agent, see the table above).
- Agents stay **small and separate from the ontology** (slide 113). Messages refer to ontology terms (`ontology: "fruitnet-v1"`).
- The report includes an ontology network diagram: nodes are entities with attributes, links are relations (slide 112).

### 3.4 PEAS and task environment (slides 60–65)
The report has a PEAS table for each agent type. Environment classification: **partially observable, stochastic, sequential, dynamic, discrete (simulated days), multi-agent**.

### 3.5 Simulation model
- 1 tick = 1 day; one "season" = 30 days.
- Each day: farmers harvest → supermarkets check stock and call for proposals → contracting and negotiation → transport subcontracting → delivery → spoilage → the Coordinator updates the blackboard.
- Events are injected on scheduled days (from scenario YAML files).

---

## 4. ★ MAS features we will demonstrate ★

Every feature is listed with its **lecture term**, the **slide**, **what happens** in FruitNet LK, and the **evidence** shown in the demo and report.

### Group A — The THREE essential features of MAS (slide 119)

| ID | Feature (lecture term) | Slide | What happens in FruitNet LK | Evidence |
|---|---|---|---|---|
| **A1** | **Communication**: ACL based on speech act theory | 83, 88, 120 | Every message carries a FIPA performative: `cfp`, `propose`, `accept-proposal`, `reject-proposal`, `inform`, `request`, `agree`, `refuse`, `failure`, `subscribe` | Message Space table: performative, sender, receiver, content, time |
| A1.1 | **Peer-to-peer** communication | 121 | Supermarket ↔ Farmer price negotiation | Conversation thread view |
| A1.2 | **Broadcasting** | 121 | Environment/Coordinator announces fuel price, rain, landslide to all | Broadcast entries highlighted |
| A1.3 | **Blackboard** | 121 | Daily **market price board** and open tenders that any agent can read or post to | Blackboard panel on the dashboard |
| A1.4 | Message = **(i) message (ii) to whom (iii) at what time (iv) in which way** | 120 | Logged fields map one-to-one to these four | Report table |
| **A2** | **Coordination: Contracting (Contract-Net Protocol)** | 130 | Supermarket (manager) advertises "500 kg mango by day 5" → farmers bid → manager selects → contractor. The farmer **subcontracts** transport to lorries | CNP sequence diagram from real logs |
| A2.1 | **Organisational (hierarchical) coordination** | 129 | Coordinator → CollectionPoints → Farmers allocate *which* fruit to send | Hierarchy diagram |
| A2.2 | *What coordination does*: **prevent chaos, satisfy global constraints, explore distinctive expertise, synchronise** | 126–127 | **"Morning party" experiment**: without coordination every farmer sends mango (yesterday's best price), leaving a mango glut and no bananas. With coordination, demand is met and waste is low | Side-by-side chart: waste kg and unmet demand kg |
| **A3** | **Negotiation: constraint relaxation**; resolving conflicts, reaching consensus | 131 | Supermarket budget Rs 250/kg vs. farmer ask Rs 320/kg. Offers converge over rounds. The farmer relaxes faster as fruit nears spoilage (utility) | Offer/counter-offer convergence chart |
| A3.1 | Competitive vs. cooperative negotiation | 131 | Competitive: farmer ↔ supermarket. Cooperative: lorries negotiate to share a load | Two example traces |

### Group B — Features that result from interaction (Benefits of Complexity, slides 14–16)

| ID | Feature (lecture term) | Slide | What happens in FruitNet LK | Evidence |
|---|---|---|---|---|
| **B1** | **Butterfly effect / non-linearity**: "a small disturbance in one location may cause large changes at a remote location" | 14, 132 | **Run A vs. Run B, same seed.** Only difference: fuel price +2% (or a 1-day landslide at Kadugannawa on the A1). One lorry's Jaffna trip becomes unprofitable → Jaffna re-tenders → buys from Dambulla → Dambulla price rises → Colombo switches to Embilipitiya bananas → Galle runs short | Divergence chart (A vs. B) of prices and stock at **remote** supermarkets + the message cascade trace |
| **B2** | **Emergent property**: "global properties emerge from the interaction… not present in any constituent" | 14, 20 | (a) The **market price** is not set by any agent; it emerges from deals. (b) **Load consolidation / hub routing** via Dambulla DEC: no agent is programmed to plan it, it emerges from local load-sharing (cf. cross-dock example, slide 160). (c) Stable **supplier relationships** emerge from trust learning | Price-over-time chart; count of shared trips; supplier network graph |
| **B3** | **Self-organisation, adaptation, resilience** | 15 | A lorry breaks down / a farmer leaves mid-run → its open contracts are automatically re-tendered → deliveries continue | Delivery rate before / during / after the failure |
| B3.1 | **Complex vs. complicated**: "removing parts, it still works" | 12 | Same as B3: "remove one kidney, a human can still live" | Report discussion |
| **B4** | **Multiple ways to achieve the goal** | 14 | Supermarket can get bananas directly from a farmer, via a collection point, or from cold storage | Path counts in the logs |
| **B5** | **Creating opportunities**: uncertainty helps another entity win | 14 | A landslide blocks the Kandy route → Kurunegala pineapple farmer wins contracts they normally lose | Contract share chart |
| **B6** | **Far from equilibrium / irreversibility** | 15 | After the disruption the system settles at a **new** equilibrium (new suppliers, new prices) and does not return to the old one | Before/after network snapshots |
| **B7** | **(1+1) > 2**: collective > sum of individuals | 12, 95 | Compare isolated agents (no communication) vs. MAS: total delivered kg, waste kg, farmer income | Results table |

### Group C — Advantages of MAS (slides 100–102)

| ID | Feature | Slide | What happens | Evidence |
|---|---|---|---|---|
| C1 | **No single point of failure** (decentralised) | 100 | Coordinator goes offline for 2 days → farmers and supermarkets keep trading peer-to-peer using cached DF entries | Trade volume continues on the chart |
| C2 | **Extensibility** (add/remove agents) | 102 | **Jaffna supermarket joins at day 12** → registers with the DF → immediately starts trading | Join event in the Message Space |
| C3 | **Robustness / maintainability / responsiveness** | 102 | Covered by B3 + C1; agents respond within the same tick | Report discussion |
| C4 | **Computational efficiency (parallel)** | 102 | All agents run concurrently (asyncio) | Architecture description |
| C5 | **Agent wrapper around a legacy system** | 100 | Transporter wraps an existing route/distance calculator; Coordinator wraps a CSV "legacy" price history | Code reference |

### Group D — Coordinator (Message agent) duties (slides 108, 110)

| ID | Duty | What happens |
|---|---|---|
| D1 | Initialise agents, manage profiles | Coordinator starts and registers every agent |
| D2 | **Authenticate** a joining agent | A fake agent without a valid token is refused (`refuse`) |
| D3 | **Suspend / terminate unethical agents** | A hoarding trader that buys and withholds stock to spike prices is detected and suspended |
| D4 | **Give rewards** | Reliable farmers get a "trusted supplier" badge and priority in tenders |
| D5 | "No business for one hour" → message to open eyes | No trades for N ticks → Coordinator broadcasts a promotion or discount call |

### Group E — Agent characteristics and rationality (slides 35, 51–56, 69–74)

| ID | Feature | Shown by |
|---|---|---|
| E1 | **Situatedness** | Every agent is bound to a location on the Sri Lanka map |
| E2 | **Works for a master** | Farmer agent acts for its farmer; supermarket agent for its manager |
| E3 | **Autonomy**: activate, execute, terminate | Agents act without user input; behaviours start and stop on their own |
| E4 | **Adaptivity: reactive / proactive / learning** | Reactive: responds to a landslide. Proactive: farmer sells early before spoilage. Learning: supermarket updates supplier **trust** (slide 130 "Trust can be an issue"); farmer adjusts minimum price from history |
| E5 | **Sociability** (cooperate, coordinate, negotiate) | Groups A1–A3 |
| E6 | **Four agent programs** | Simple reflex (Environment), Model-based (Transporter, CollectionPoint), Goal-based (Supermarket), Utility-based (Farmer) |
| E7 | **CMAS vs. SMAS** | Lorries cooperate (CMAS); farmers and supermarkets compete (SMAS) |

**Minimum must-demo set** (if time is short): A1, A2, A2.2, A3, B1, B2, B3, C2, D3.

---

## 5. Demo scenarios (each is one command)

| Scenario file | Features covered | Story |
|---|---|---|
| `s1_normal_day.yaml` | A1, A1.1–A1.4, A2, A3, E1–E6 | A normal trading day: CNP + negotiation + broadcast + blackboard |
| `s2_no_coordination.yaml` vs `s2_with_coordination.yaml` | A2.1, A2.2, B7 | "Morning party" experiment |
| `s3_butterfly_A.yaml` vs `s3_butterfly_B.yaml` | B1, B5, B6 | Same seed; tiny fuel / landslide change |
| `s4_emergence.yaml` | B2, B4 | 30-day season; watch price, hub routing and supplier network emerge |
| `s5_failure.yaml` | B3, C1, C3 | Lorry breakdown + Coordinator outage |
| `s6_extensibility.yaml` | C2, D1, D2 | Jaffna joins; a fake agent is refused |
| `s7_unethical.yaml` | D3, D4, D5 | Hoarder detected and suspended; rewards; idle-market promotion |
| `full_season.yaml` | All | Combined 30-day run for the final presentation |

Run: `python -m fruitnet run scenarios/s3_butterfly_B.yaml` → dashboard at `http://localhost:8501`.

---

## 6. Project structure

```
MAS/
├── PLAN.md
├── README.md
├── requirements.txt          # spade, streamlit, plotly, pyyaml, pandas, networkx, pytest
├── fruitnet/
│   ├── __main__.py           # CLI: run scenario, launch dashboard
│   ├── ontology.py           # common ontology: fruits, grades, locations, routes
│   ├── acl.py                # FIPA-ACL helpers: make_msg(performative, ontology, content)
│   ├── protocols/
│   │   ├── contract_net.py   # CNP initiator / participant behaviours
│   │   └── negotiation.py    # constraint-relaxation negotiation
│   ├── agents/
│   │   ├── coordinator.py    # message agent + Message Space + blackboard
│   │   ├── df.py             # Directory Facilitator (yellow pages)
│   │   ├── farmer.py
│   │   ├── collection_point.py
│   │   ├── transporter.py
│   │   ├── supermarket.py
│   │   ├── hotel.py
│   │   └── environment.py
│   ├── sim/clock.py          # day ticks, synchronisation
│   ├── sim/metrics.py        # event log (JSONL/SQLite) + metrics
│   └── dashboard/app.py      # Streamlit: map, Message Space, blackboard, charts
├── scenarios/*.yaml
├── data/                     # locations, distances, legacy price CSV
└── tests/
```

---

## 7. Implementation phases

| Phase | Work | Done when |
|---|---|---|
| **0. Study SPADE** (slide 90) | Install, run the built-in server, agents, behaviours, messages and templates, presence, web UI | Two agents exchange a FIPA `request`/`inform` |
| **1. Design** | Ontology network diagram, agent table, PEAS, interaction diagrams | Design chapter drafted |
| **2. Platform pieces** | Coordinator, DF, ACL helpers, clock, event logger | Agents register and appear in the Message Space |
| **3. Core agents + protocols** | Farmer, Supermarket, Transporter, CollectionPoint; CNP; negotiation | s1 runs end to end |
| **4. Dynamics** | Environment events, spoilage, failures, runtime joining, trust learning, unethical agent | s2–s7 run |
| **5. Dashboard** | Map with agents and flows, Message Space, blackboard, charts | All evidence visible live |
| **6. Evidence** | Run every scenario, capture charts and screenshots, record a demo video | Evidence pack complete |
| **7. Viva Mode + rehearsal** | Feature menu, live controls, fallback results, feature → code map, Q&A prep (see §9) | Every must-demo feature can be shown in < 2 min |
| **8. Report + presentation** | See §8 | Submission ready |

---

## 8. Report structure (follows course topics)

1. Introduction: fruit distribution in Sri Lanka as a **Complex System** (many entities, dynamic, interconnected, distributed, uncertain; slides 8–9)
2. Why MAS: conventional vs. multi-agent software (slide 104), advantages (slides 100–102)
3. Framework study: SPADE, XMPP, FIPA-ACL, platform services (slides 77, 83–88)
4. Design: Request/Resource/Message architecture, ontology, agent programs, PEAS, task environment
5. Implementation
6. **Demonstration of MAS features**: one subsection per feature ID (A1 … E7) with evidence
7. Discussion: limitations, unexpected emergent behaviour, MAS vs. Mobile Agents (slides 161–174)
8. Conclusion

---

## 9. Assessment format: individual work + viva with live demo

The assignment is **individual** and assessed in a **viva** where the completed system is used to **demonstrate MAS features**. This shapes the build:

### 9.1 "Viva Mode" in the dashboard
- A **feature menu** listing the IDs from §4 (A1 Communication, A2 Contracting, B1 Butterfly effect, …).
- Selecting a feature **runs its scenario** and **highlights the evidence**: filters the Message Space to the relevant messages and opens the right chart, with a one-line caption in lecture wording (e.g. *"Butterfly effect: a small disturbance in one location causes large changes at a remote location (slide 14)"*).
- **Live controls** so the examiner can act on the system: add an agent, kill a lorry, inject a landslide or fuel change, toggle the Coordinator on/off, change the seed.
- Each scenario finishes in **≤ 60 seconds** (accelerated clock). Precomputed results for the A vs. B comparisons serve as a **fallback** if anything fails live.

### 9.2 Reliability for the live demo
- Everything runs **offline on the laptop** (built-in SPADE server, no cloud or API keys).
- One-command start: `python -m fruitnet viva`.
- Fixed seeds, so every run during the viva matches the rehearsed result.
- A recorded backup video of every scenario.

### 9.3 Viva preparation
- **Feature → code map**: for each feature ID, the file and behaviour that implements it (so "show me where negotiation happens" is answered instantly).
- **Likely questions** with answers in lecture wording, e.g.:
  - Why is this a complex system and not just a complicated one? (slides 8, 12)
  - Which agent program does each agent use, and why? (slides 69–74)
  - Where is the emergent property? Which agent computes the market price? (None: that's the point.)
  - How does the butterfly effect arise from communication, coordination and negotiation? (slide 132)
  - Why do you need a coordinator if MAS is decentralised? (slide 100)
  - Why not Request/Resource/Message vs. ontology-based architecture? (slides 108, 112)
  - MAS vs. Mobile Agents: why is this not a mobile agent system? (slides 161, 169)
  - Why SPADE, and how does it relate to FIPA? (slides 79, 83–84)
- A short slide deck (≈8 slides): problem → architecture → ontology → agents → features → results.

### 9.4 Scope for an individual project
Build the **must-demo set** first (A1, A2, A2.2, A3, B1, B2, B3, C2, D3) together with Viva Mode. Add the remaining features only after that set is solid and rehearsed.

## 10. Still to confirm
- Viva / submission date (to schedule the phases)
- Is a written report required, or is the viva + code the full deliverable?
