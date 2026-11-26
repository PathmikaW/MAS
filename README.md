# FruitNet LK — Multi-Agent System for Fruit Distribution in Sri Lanka

IT6415 Software Agents and Swarm Intelligence (MSc in AI, B18) — Assignment

A multi-agent system in which farmers, supermarkets, lorries and a coordinator
trade fruit through FIPA-ACL messages. Built with **SPADE** (Smart Python Agent
Development Environment).

## Setup (once)

```bash
cd MAS
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

SPADE is installed from PyPI with pip. Nothing else needs to be downloaded:
the program starts the SPADE XMPP server (the agent platform) automatically.

## Run

```bash
.venv/bin/python -m fruitnet                  # menu: choose a MAS feature to demonstrate
.venv/bin/python -m fruitnet run butterfly    # run one scenario
.venv/bin/python -m fruitnet all              # run every scenario
.venv/bin/python -m fruitnet list             # list scenarios
```

| Scenario | MAS feature demonstrated |
|---|---|
| `communication` | Communication (FIPA-ACL; peer-to-peer, broadcast, blackboard), Contract-Net, negotiation |
| `coordination` | Coordination: with vs without the Coordinator ("morning party") |
| `butterfly` | Butterfly effect: light rain at Embilipitiya changes deliveries in Jaffna |
| `emergence` | Emergent properties: market price and supplier network |
| `resilience` | Self-organisation / resilience: a lorry breaks down, a farmer leaves |
| `extensibility` | Extensibility + authentication: agents join while running |
| `governance` | Coordinator suspends a hoarding (unethical) trader |

Each scenario prints the **Message Space** (every ACL message: day, phase,
sender, receiver, performative, protocol, content) and saves its charts to
`output/<scenario>/`. With `--open` (used by the menu) the charts open
automatically on macOS.

Running all seven scenarios takes about 4 minutes. Runs are **deterministic** (fixed seed), so a demonstration gives the same
result every time.

## Project structure

```
fruitnet/
  ontology.py          common ontology: fruits, towns, distances, transport cost, market rules
  message_space.py     Message Space: records/prints every ACL message
  agents/
    base.py            FruitAgent: FIPA-ACL sending, DF search, blackboard, registration
    coordinator.py     Message agent: DF, blackboard, harvest quotas, rule enforcement
    farmer.py          Resource agent, utility-based
    supermarket.py     Request agent, goal-based, Contract-Net manager, negotiation, trust
    transporter.py     Resource agent (lorry), model-based, sub-contractor
    environment.py     Simple reflex agent: market-day clock, weather and fuel news
    rogue.py           Hoarding trader and unauthenticated buyer
  simulation.py        the world (who is where), runs one simulation, starts the SPADE server
  scenarios.py         the seven demonstrations
  charts.py            evidence charts (matplotlib)
docs/
  FruitNet_LK_Assignment.md/.docx   assignment document (submission)
  Viva_Run_Guide.md                 commands and talking points for every scenario
  FruitNet_LK_Explained.md          how the system works, feature by feature, with viva Q&A
  ontology_diagram.py               draws docs/figures/ontology.png
  build_docx.py                     rebuilds the .docx from the .md
```
