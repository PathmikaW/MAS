# FruitNet LK — Viva Run Guide

All commands are run from the project folder:

```bash
cd /Users/tmpw/MSc/Sem05/IT6415/Assignment/MAS
```

---

## 0. Before the viva (once)

**Check the setup works** (only needed on a new machine):

```bash
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

**Rehearse everything once** (about 4 minutes). This also refreshes every chart in `output/`:

```bash
.venv/bin/python -m fruitnet all
```

Each run starts its own SPADE server on free ports and stops it when it finishes, so an old
server left over from an earlier run cannot block it. **If a run ever stops with "could not
connect to the SPADE server"**, close any other FruitNet runs, clean up old servers and run again:

```bash
pkill -f "spade.cli run"
```

Tips:
- Make the terminal wide (full screen); Message Space lines are long.
- The first run after installing builds a font cache, so it takes a few seconds longer.
- Every run uses seed 7, so you get exactly the same numbers as in the rehearsal.

---

## 1. Two ways to run

**A. The menu.** Pick a number; the charts open automatically when the scenario finishes.

```bash
.venv/bin/python -m fruitnet
```

| Menu no. | Scenario |
|---|---|
| 1 | communication |
| 2 | coordination |
| 3 | butterfly |
| 4 | emergence |
| 5 | resilience |
| 6 | extensibility |
| 7 | governance |

**B. Direct commands.** Recommended for the viva, because you control the order. Add `--open` to
open the charts automatically.

```bash
.venv/bin/python -m fruitnet run <scenario> --open
```

List the scenario names:

```bash
.venv/bin/python -m fruitnet list
```

---

## 2. Presentation order: the system first, then the features

### Step 1 — Show the system working: `communication` (~15 s)

```bash
.venv/bin/python -m fruitnet run communication --open
```

**What it is:** 3 normal market days. Day 1 starts with a small fuel price change (Rs 370 → 372),
which is broadcast to every agent. That is the only event.

**What you see:** the live **Message Space** for Day 1. It lists every message to and from
Supermarket-Colombo, plus the broadcasts. Each line shows the day, phase, sender, receiver,
performative, protocol and content. After that come the daily summary lines.

**What to say / point at:**
1. "This is FruitNet: 5 farmers, 4 supermarkets, 4 lorries, a Coordinator and an Environment agent,
   all SPADE agents on an XMPP platform."
2. The `=>> ALL(14)` lines are **broadcasting** (the Environment announces each phase and the news).
3. `[blackboard]` lines: Colombo **posts its needs on the blackboard**.
4. `[df-search]` lines: Colombo asks the **DF (yellow pages)** who sells each fruit.
5. **Contract-Net:** `cfp` to the farmers, then `propose` / `refuse`, then `accept-proposal` /
   `reject-proposal`, then `inform` (confirmed) or `failure` (sold out).
6. **Negotiation:** `[negotiation]` lines. Colombo offers 232.00 for Dambulla mango; Dambulla holds
   233.30; Colombo accepts the counter-offer.
7. **Sub-contracting:** `[delivery]` lines from lorries (the farmer hired the lorry).
8. The summary at the end gives the message count, the performatives, and the three communication
   modes (peer-to-peer / broadcast / blackboard).

**Charts:** `communication.png` (messages by performative and mode) and `negotiation.png`
(offers converging round by round).

**Optional — show one full negotiation from the saved Message Space:**

```bash
grep '"NEG-Supermarket-Jaffna-Farmer-Kurunegala-banana-D3"' output/communication/message_space.jsonl | .venv/bin/python -c "
import sys, json
for line in sys.stdin:
    r = json.loads(line); print(r['sender'], '->', r['receiver'], r['performative'], r['content'])"
```

You will see Jaffna offer 132.00, Kurunegala ask 145.92, Jaffna 137.28, and Kurunegala 142.01.
Jaffna then accepts 142.01 through the Contract-Net.

### Step 2 — Let the market run: `emergence` (~35 s)

```bash
.venv/bin/python -m fruitnet run emergence --open
```

**What it is:** 15 normal market days. **Nothing is injected.**

**What you see:** one summary line per day (market price of each fruit, unmet demand, waste, deals,
messages).

**What to say:**
- "No agent sets the market price. It is only the average of the prices the agents agreed, so it
  is an **emergent property**."
- "No agent plans who supplies whom. The supplier network self-organises from price, distance and
  trust."

**Charts:** `market_price.png` and `supplier_network.png`.

Then say: **"Now I change the environment to show specific features."**

### Step 3 — Coordination: `coordination` (~45 s)

```bash
.venv/bin/python -m fruitnet run coordination --open
```

**What it is:** the same 10 days, run twice: A without the Coordinator's quotas, B with them.

**Say:** "Without coordination, every farmer brings mango because it has the best price. The mango
price falls, 1,337 kg spoils, and at first nobody brings bananas: the morning-party example.
With coordination, unmet demand drops from 22.8% to 12.4% and waste is zero. Coordination
**prevents chaos** and **satisfies global constraints**: (1+1)>2."

**Chart:** `coordination.png`.

### Step 4 — Butterfly effect: `butterfly` (~70 s)

```bash
.venv/bin/python -m fruitnet run butterfly --open
```

**What it is:** two 15-day runs with the same seed. In Run B, light rain at Embilipitiya on Day 2
reduces that farm's harvest by 5%: 18 kg of fruit, one farm, one day.

**What you see:** the **cascade list**, the first day each agent behaved differently.
Embilipitiya changes on Day 2, Kandy on Day 3, Colombo and Galle on Day 4, and **Jaffna on Day 5**.

**Say:** "Jaffna never buys from Embilipitiya, yet its deliveries change. The disturbance travels
through **communication** (orders fail), **coordination** (quotas change) and **negotiation**
(prices adapt). Trust learning makes it non-linear."

**Chart:** `butterfly.png` (deliveries per supermarket, Run A vs Run B).

### Step 5 — Resilience: `resilience` (~55 s)

```bash
.venv/bin/python -m fruitnet run resilience --open
```

**What you see:**
- Day 4: Lorry-Dambulla BROKE DOWN. Farmer-Dambulla's transport `cfp` goes to **4** lorries but
  only **3** `propose`.
- Day 6 vs Day 7: the Coordinator's quota `request`s go to **5** farmers, then to **4** after
  Farmer-Anuradhapura leaves. The other farmers get bigger quotas (Dambulla mango 231 → 314).

**Say:** "Parts were removed and the system keeps working: complex, not complicated. Demand met is
87.2% normally and 89.0% with the failures. There is no single point of failure."

**Charts:** `service_level.png` and `lorry_trips.png` (Lorry-Kurunegala takes over:
5.3 → 12.8 deliveries a day).

### Step 6 — Extensibility and authentication: `extensibility` (~20 s)

```bash
.venv/bin/python -m fruitnet run extensibility --open
```

**What you see:**
- Day 3: Unknown-Buyer (no token): the Coordinator answers its registration with `refuse`. When it
  still sends a `cfp` to Farmer-Dambulla, the farmer also replies `refuse` ("not a registered
  buyer").
- Day 4: Supermarket-Negombo: register, `agree`, DF search, `cfp`, deals and deliveries on the same
  day.

**Say:** "Agents are loosely coupled. A new agent joined while the system was running, and nothing
else was changed. The message agent **authenticates** who may join."

**Chart:** `new_agent.png`.

### Step 7 — Coordinator control: `governance` (~45 s)

```bash
.venv/bin/python -m fruitnet run governance --open
```

**What you see:** Trader-Pettah joins on Day 3. The Coordinator WARNS it on Day 3 (833 kg of mango
against a 600 kg limit), then SUSPENDS it on Day 4 and broadcasts a blacklist to the farmers.

**Say:** "One duty of the message agent is to suspend or terminate unethical agents."

**Charts:** `mango_shortage.png` and `mango_price.png`.

---

## 3. All commands in one place

```bash
cd /Users/tmpw/MSc/Sem05/IT6415/Assignment/MAS

.venv/bin/python -m fruitnet run communication --open   # Communication, Contract-Net, negotiation
.venv/bin/python -m fruitnet run emergence --open       # Emergent price + supplier network
.venv/bin/python -m fruitnet run coordination --open    # With vs without coordination
.venv/bin/python -m fruitnet run butterfly --open       # Butterfly effect
.venv/bin/python -m fruitnet run resilience --open      # Self-organisation / resilience
.venv/bin/python -m fruitnet run extensibility --open   # New agent joins, fake agent refused
.venv/bin/python -m fruitnet run governance --open      # Hoarder warned and suspended

.venv/bin/python -m fruitnet                            # menu
.venv/bin/python -m fruitnet all                        # run everything (no charts opened)
pkill -f "spade.cli run"                                # only if a stale server blocks a run
```

Charts and logs are saved in `output/<scenario>/`. Open them any time with:

```bash
open output/butterfly/butterfly.png
```
