"""Draw the FruitNet LK ontology (lecture slides 111-112): nodes are entities
with their attributes, links are relations.

    .venv/bin/python docs/ontology_diagram.py   ->  docs/figures/ontology.png
"""

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures", "ontology.png")

COMMON = ("#e3effc", "#257de0")    # common ontology entity (fill, border)
AGENT = ("#fde9dd", "#f47230")     # agent with its personal ontology
TEXT, TEXT2 = "#191919", "#555555"

# name: (x, y, kind, [attributes])
NODES = {
    "Fruit": (7.0, 7.4, COMMON, ["name", "base_price (Rs/kg)", "shelf_life (days)"]),
    "Blackboard": (12.2, 7.4, COMMON, ["market_price per fruit", "fuel_price", "needs, farm stock"]),
    "Coordinator": (17.4, 7.4, AGENT, ["DF (yellow pages)", "suspended agents", "warnings"]),
    "Farmer": (1.8, 4.2, AGENT, ["location, crops", "capacity (kg/day)", "stock batches [kg, age]",
                                 "asking price", "blacklist"]),
    "Order / Contract": (7.0, 4.2, COMMON, ["fruit, kg, price", "buyer, seller", "deliver_to"]),
    "Supermarket": (12.2, 4.2, AGENT, ["location", "daily demand", "stock, target stock",
                                       "target / max price", "trust in each farmer"]),
    "Market rule": (17.4, 4.2, COMMON, ["max 600 kg / fruit / day", "registration token"]),
    "Town": (7.0, 0.9, COMMON, ["name (Colombo, Dambulla ...)", "latitude, longitude",
                                "distance_km to other towns"]),
    "Lorry": (17.4, 0.9, AGENT, ["base town", "cost factor", "fuel price (belief)"]),
}

# (from, to, label)
EDGES = [
    ("Farmer", "Fruit", "grows"),
    ("Supermarket", "Fruit", "demands"),
    ("Order / Contract", "Fruit", "of fruit"),
    ("Order / Contract", "Farmer", "seller\n(contractor)"),
    ("Order / Contract", "Supermarket", "buyer\n(manager)"),
    ("Order / Contract", "Town", "deliver to"),
    ("Farmer", "Town", "located in"),
    ("Supermarket", "Town", "located in"),
    ("Lorry", "Town", "based in"),
    ("Lorry", "Supermarket", "delivers to\n(sub-contractor)"),
    ("Blackboard", "Fruit", "market\nprice of"),
    ("Coordinator", "Blackboard", "maintains"),
    ("Coordinator", "Market rule", "enforces"),
    ("Market rule", "Supermarket", "limits\nbuyers"),
]

W, LINE = 3.3, 0.33


def box_height(attrs):
    return 0.55 + LINE * len(attrs)


def border_point(name, toward):
    """Point where the line from a box centre towards `toward` leaves the box."""
    x, y, _kind, attrs = NODES[name]
    dx, dy = toward[0] - x, toward[1] - y
    hw, hh = W / 2 + 0.08, box_height(attrs) / 2 + 0.08
    t = min(hw / abs(dx) if dx else float("inf"), hh / abs(dy) if dy else float("inf"))
    return x + dx * t, y + dy * t


def main():
    fig, ax = plt.subplots(figsize=(16, 8.6))
    ax.set_xlim(-0.1, 19.3)
    ax.set_ylim(-0.3, 8.6)
    ax.axis("off")

    for src, dst, label in EDGES:
        p1 = border_point(src, NODES[dst][:2])
        p2 = border_point(dst, NODES[src][:2])
        ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=14, color="#888888",
                                     linewidth=1.3, shrinkA=0, shrinkB=0, zorder=1))
        ax.text((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, label, fontsize=9, color=TEXT2,
                ha="center", va="center", style="italic", linespacing=1.1,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none"), zorder=2)

    for name, (x, y, (fill, edge), attrs) in NODES.items():
        h = box_height(attrs)
        ax.add_patch(FancyBboxPatch((x - W / 2, y - h / 2), W, h, boxstyle="round,pad=0.05,rounding_size=0.15",
                                    fc=fill, ec=edge, linewidth=1.6, zorder=3))
        top = y + h / 2
        ax.text(x, top - 0.28, name, ha="center", va="center", fontsize=11, fontweight="bold",
                color=TEXT, zorder=4)
        ax.plot([x - W / 2 + 0.1, x + W / 2 - 0.1], [top - 0.5, top - 0.5], color=edge,
                linewidth=0.8, zorder=4)
        for i, attr in enumerate(attrs):
            ax.text(x - W / 2 + 0.18, top - 0.72 - i * LINE, attr, ha="left", va="center",
                    fontsize=9, color=TEXT, zorder=4)

    ax.legend(handles=[Patch(fc=COMMON[0], ec=COMMON[1], label="Common ontology (shared by all agents)"),
                       Patch(fc=AGENT[0], ec=AGENT[1], label="Agent + its personal ontology")],
              loc="lower left", frameon=False, fontsize=10)
    ax.set_title("FruitNet LK ontology: entities (nodes with attributes) and relations (links)",
                 loc="left", fontsize=13, fontweight="bold", color=TEXT)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    fig.savefig(OUT, bbox_inches="tight", dpi=120)
    print("Saved", OUT)


if __name__ == "__main__":
    main()
