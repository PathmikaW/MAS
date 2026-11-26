"""FruitNet LK - command line.

    python -m fruitnet                 viva menu (choose a feature to demonstrate)
    python -m fruitnet run butterfly   run one scenario
    python -m fruitnet all             run every scenario
    python -m fruitnet list            list scenarios
"""

import subprocess
import sys

import spade

from .message_space import BOLD, DIM, RESET
from .scenarios import SCENARIOS
from .simulation import ensure_server, quiet_logs

BANNER = f"""{BOLD}
  FruitNet LK - Multi-Agent System for distributing fruits from farmers to supermarkets
  IT6415 Software Agents and Swarm Intelligence | Framework: SPADE (Python, FIPA-ACL over XMPP){RESET}
"""


def run_one(name, open_charts=False):
    quiet_logs()
    ensure_server()
    func, _title = SCENARIOS[name]
    result = {}

    async def main():
        result["paths"] = await func()

    spade.run(main())
    if open_charts and sys.platform == "darwin":
        pngs = [p for p in result.get("paths", []) if p.endswith(".png")]
        if pngs:
            subprocess.run(["open", *pngs])


def menu():
    names = list(SCENARIOS)
    server = ensure_server()   # keep one platform server alive for the whole session
    while True:
        print(BANNER)
        for i, name in enumerate(names, 1):
            print(f"   {BOLD}{i}{RESET}. {SCENARIOS[name][1]}")
        print(f"   {BOLD}q{RESET}. quit\n")
        choice = input("Choose a feature to demonstrate: ").strip().lower()
        if choice in ("q", "quit", "exit"):
            break
        if choice.isdigit() and 1 <= int(choice) <= len(names):
            # each scenario runs in its own process (fresh SPADE container)
            subprocess.run([sys.executable, "-m", "fruitnet", "run", names[int(choice) - 1], "--open"])
            input(f"\n{DIM}Press Enter to return to the menu...{RESET}")
    if server:
        server.terminate()


def main(argv):
    if not argv:
        menu()
    elif argv[0] == "list":
        for name, (_f, title) in SCENARIOS.items():
            print(f"{name:<14} {title}")
    elif argv[0] == "run" and len(argv) > 1 and argv[1] in SCENARIOS:
        run_one(argv[1], open_charts="--open" in argv)
    elif argv[0] == "all":
        ensure_server()
        for name in SCENARIOS:
            subprocess.run([sys.executable, "-m", "fruitnet", "run", name])
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
