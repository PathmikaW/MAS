# IT6415 Assignment — Plan (final)

## FruitNet LK: a Multi-Agent System for distributing fruits from farmers to supermarkets in Sri Lanka

Based on the lecture slides (Prof. Asoka Karunananda, IT6415, MSc AI B18, 2026).
Slide numbers in brackets.

## 1. Requirement (slides 90–91)
- "Do a similar **local solution** for your Assignment"
- "The first step is to **study one framework carefully**"
- "The assignment should **show MAS features**" ← main target (individual work, shown in a viva)
- Chosen suggestion (slide 91): *Distribution of fruits from farmers to different supermarkets in the country*.
- Slide 119: butterfly effect, emergent properties, self-organisation and adaptation are results of the
  THREE essential features **Communication, Coordination, Negotiation**.

## 2. Decisions
| Item | Decision |
|---|---|
| Framework | **SPADE 4** (Python; listed on slide 79; FIPA-ACL performatives over XMPP) |
| Platform | SPADE XMPP server started automatically (agent platform: naming, location, communication — slide 77) |
| Architecture | Request / Resource / Message agents (slide 108), hybrid: peer-to-peer trading + coordinator oversight (slide 133) |
| Evidence | Terminal **Message Space** (slide 108) + PNG charts per scenario |
| Scope | Kept simple: 5 farmers, 4 supermarkets, 4 lorries, Coordinator, Environment (+ agents that join during demos) |

## 3. Agents
| Agent | Role (slide 108) | Agent program (slides 69–74) |
|---|---|---|
| Farmer ×5 (Dambulla, Embilipitiya, Kurunegala, Anuradhapura, Matale) | Resource | Utility-based |
| Supermarket ×4 (Colombo, Kandy, Galle, Jaffna) | Request | Goal-based (+ learns trust) |
| Lorry ×4 (Colombo, Dambulla, Kurunegala, Galle) | Resource (sub-contractor) | Model-based |
| Coordinator | Message agent: DF, blackboard, quotas, rules | Model-based |
| Environment | Market-day clock, weather and fuel news | Simple reflex |
| Supermarket-Negombo, Trader-Pettah, Unknown-Buyer | Join during demos | — |

## 4. Features demonstrated (scenario → feature)
| # | Scenario | Feature (lecture term) | Slides |
|---|---|---|---|
| 1 | `communication` | Communication (FIPA-ACL, speech acts; peer-to-peer, broadcast, blackboard), Contract-Net, sub-contracting, Negotiation | 83–88, 120–121, 130–131 |
| 2 | `coordination` | Coordination with vs without coordinator ("morning party"); (1+1)>2 | 12, 126–129 |
| 3 | `butterfly` | Butterfly effect | 14, 132 |
| 4 | `emergence` | Emergent properties (market price, supplier network) | 14, 20, 104 |
| 5 | `resilience` | Self-organisation, resilience, robustness; complex vs complicated | 12, 15, 100–102 |
| 6 | `extensibility` | Extensibility; authentication by the message agent | 102, 108–110 |
| 7 | `governance` | Message agent suspends an unethical agent | 108–110 |

## 5. Steps
1. Study SPADE: agents, behaviours, messages, templates, XMPP server ✔
2. Common ontology and Message Space ✔
3. Agents and protocols (DF, blackboard, Contract-Net, negotiation, transport sub-contracting) ✔
4. Scenarios, charts and viva menu ✔
5. Check determinism (same seed → identical runs) ✔
6. Short assignment document (`docs/`) ✔
