# IT6415 Assignment — Plan (final)

## FruitNet LK: a Multi-Agent System for distributing fruits from farmers to supermarkets in Sri Lanka

## 1. Requirement
- "Do a similar **local solution** for your Assignment"
- "The first step is to **study one framework carefully**"
- "The assignment should **show MAS features**" ← main target (individual work, shown in a viva)
- Chosen suggestion: *Distribution of fruits from farmers to different supermarkets in the country*.
- Butterfly effect, emergent properties, self-organisation and adaptation are results of the
  THREE essential features **Communication, Coordination, Negotiation**.

## 2. Decisions
| Item | Decision |
|---|---|
| Framework | **SPADE 4** (Python; FIPA-ACL performatives over XMPP) |
| Platform | SPADE XMPP server started automatically (agent platform: naming, location, communication) |
| Architecture | Request / Resource / Message agents, hybrid: peer-to-peer trading + coordinator oversight |
| Evidence | Terminal **Message Space** + PNG charts per scenario |
| Scope | Kept simple: 5 farmers, 4 supermarkets, 4 lorries, Coordinator, Environment (+ agents that join during demos) |

## 3. Agents
| Agent | Role | Agent program |
|---|---|---|
| Farmer ×5 (Dambulla, Embilipitiya, Kurunegala, Anuradhapura, Matale) | Resource | Utility-based |
| Supermarket ×4 (Colombo, Kandy, Galle, Jaffna) | Request | Goal-based (+ learns trust) |
| Lorry ×4 (Colombo, Dambulla, Kurunegala, Galle) | Resource (sub-contractor) | Model-based |
| Coordinator | Message agent: DF, blackboard, quotas, rules | Model-based |
| Environment | Market-day clock, weather and fuel news | Simple reflex |
| Supermarket-Negombo, Trader-Pettah, Unknown-Buyer | Join during demos | — |

## 4. Features demonstrated (scenario → feature)
| # | Scenario | Feature |
|---|---|---|
| 1 | `communication` | Communication (FIPA-ACL, speech acts; peer-to-peer, broadcast, blackboard), Contract-Net, sub-contracting, Negotiation |
| 2 | `coordination` | Coordination with vs without coordinator ("morning party"); (1+1)>2 |
| 3 | `butterfly` | Butterfly effect |
| 4 | `emergence` | Emergent properties (market price, supplier network) |
| 5 | `resilience` | Self-organisation, resilience, robustness; complex vs complicated |
| 6 | `extensibility` | Extensibility; authentication by the message agent |
| 7 | `governance` | Message agent suspends an unethical agent |

## 5. Steps
1. Study SPADE: agents, behaviours, messages, templates, XMPP server ✔
2. Common ontology and Message Space ✔
3. Agents and protocols (DF, blackboard, Contract-Net, negotiation, transport sub-contracting) ✔
4. Scenarios, charts and viva menu ✔
5. Check determinism (same seed → identical runs) ✔
6. Short assignment document (`docs/`) ✔
