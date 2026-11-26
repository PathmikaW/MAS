"""Message Space (lecture slide 108).

"We can build a message space to display all message passing."

Every ACL message sent by any agent is recorded here with the four things
that matter in communication (slide 120): (i) the message, (ii) to whom,
(iii) at what time, (iv) in which way (performative + protocol).
"""

import json

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
COLORS = {
    "cfp": "\033[94m",               # blue
    "propose": "\033[96m",           # cyan
    "accept-proposal": "\033[92m",   # green
    "reject-proposal": "\033[91m",   # red
    "refuse": "\033[91m",
    "failure": "\033[91m",
    "inform": "\033[37m",            # grey/white
    "request": "\033[95m",           # magenta
    "agree": "\033[92m",
    "query-ref": "\033[33m",         # yellow
}


def short(content: dict) -> str:
    text = json.dumps(content, separators=(", ", ": "))
    return text if len(text) <= 90 else text[:87] + "..."


class MessageSpace:
    def __init__(self, label: str = "", show=None, echo: bool = True):
        self.label = label
        self.records = []      # every message sent on the platform
        self.events = []       # important happenings (highlighted)
        self.show = show       # filter function(record) -> bool for printing
        self.echo = echo
        self.day = 0
        self.phase = ""

    def log(self, sender, receivers, performative, protocol, content, conversation=None):
        broadcast = len(receivers) > 1
        rec = {
            "day": self.day,
            "phase": self.phase,
            "sender": sender,
            "receiver": "ALL(%d)" % len(receivers) if broadcast else receivers[0],
            "receivers": list(receivers),
            "performative": performative,
            "protocol": protocol,
            "mode": "blackboard" if protocol == "blackboard" else
                    "broadcast" if broadcast else "peer-to-peer",
            "conversation": conversation,
            "content": json.loads(json.dumps(content)),   # snapshot at send time
        }
        self.records.append(rec)
        if self.echo and self.show is not None and self.show(rec):
            print(self.format(rec))

    def format(self, rec) -> str:
        color = COLORS.get(rec["performative"], "")
        arrow = "=>>" if rec["mode"] == "broadcast" else "-->"
        return (f"{DIM}D{rec['day']:02d} {rec['phase']:<9}{RESET} "
                f"{rec['sender']:<22} {arrow} {rec['receiver']:<22} "
                f"{color}{rec['performative']:<15}{RESET} {DIM}[{rec['protocol']}]{RESET} "
                f"{short(rec['content'])}")

    def event(self, text: str, kind: str = "event"):
        self.events.append({"day": self.day, "kind": kind, "text": text})
        if self.echo:
            print(f"{BOLD}\033[93m  >> D{self.day:02d} {text}{RESET}")

    def save(self, path):
        with open(path, "w") as f:
            for rec in self.records:
                f.write(json.dumps(rec) + "\n")
