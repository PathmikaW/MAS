"""Charts used as evidence for each MAS feature (saved as PNG files)."""

from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402,F401
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

from .ontology import FRUITS  # noqa: E402

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
BLUES = LinearSegmentedColormap.from_list("blues", ["#f4f8fe", "#9dc8f7", "#257de0", "#0e3d7e"])
FRUIT_COLOR = dict(zip(FRUITS, SERIES))

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": "#bbbbbb", "axes.labelcolor": TEXT2,
    "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.titleweight": "bold",
    "axes.titlesize": 11, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "legend.frameon": False,
    "figure.dpi": 110,
})


def _days(rec):
    return sorted(rec.daily)


def _sum(rec, day, prefix, suffix=""):
    return sum(v for k, v in rec.daily[day].items() if k.startswith(prefix) and k.endswith(suffix))


def _markers(ax, markers):
    for day, label in markers or []:
        ax.axvline(day, color="#999999", linestyle="--", linewidth=1)
        ax.annotate(label, (day, 1), xycoords=("data", "axes fraction"), xytext=(4, -12),
                    textcoords="offset points", fontsize=8, color=TEXT2)


def _save(fig, path, title):
    fig.suptitle(title, fontsize=13, fontweight="bold", color=TEXT, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


# ------------------------------------------------------------------ market price
def market_price(rec, path, title, markers=None):
    fig, ax = plt.subplots(figsize=(9, 4.5))
    days = sorted(rec.prices)
    for fruit in FRUITS:
        ys = [rec.prices[d][fruit] for d in days]
        ax.plot(days, ys, color=FRUIT_COLOR[fruit], linewidth=2, marker="o", markersize=4, label=fruit)
        ax.annotate(f"{fruit} {ys[-1]:.0f}", (days[-1], ys[-1]), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=9, color=TEXT)
    _markers(ax, markers)
    ax.set_xlabel("Day")
    ax.set_ylabel("Market price (Rs/kg)")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4)
    ax.set_xlim(days[0] - 0.5, days[-1] + 2.5)
    return _save(fig, path, title)


# ------------------------------------------------------------------ supplier network
def supplier_network(rec, path, title):
    kg = defaultdict(float)
    for t in rec.trades:
        kg[(t["seller"], t["buyer"])] += t["kg"]
    sellers = sorted({s for s, _ in kg})
    buyers = sorted({b for _, b in kg})
    grid = [[kg[(s, b)] / 1000 for b in buyers] for s in sellers]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    im = ax.imshow(grid, cmap=BLUES, aspect="auto")
    ax.grid(False)
    ax.set_xticks(range(len(buyers)), [b.replace("Supermarket-", "SM-") for b in buyers])
    ax.set_yticks(range(len(sellers)), sellers)
    vmax = max(max(r) for r in grid) or 1
    for i, row in enumerate(grid):
        for j, v in enumerate(row):
            ax.text(j, i, f"{v:.1f} t", ha="center", va="center", fontsize=9,
                    color="white" if v > 0.55 * vmax else TEXT)
    fig.colorbar(im, ax=ax, label="Fruit traded (tonnes)")
    return _save(fig, path, title)


# ------------------------------------------------------------------ with vs without
def compare_runs(runs, path, title):
    """runs: {label: rec}. Small multiples: unmet demand and waste per fruit."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    fruits = list(FRUITS)
    width = 0.38
    for ax, metric, label in [(axes[0], "unmet:", "Unmet customer demand (kg)"),
                              (axes[1], "waste:", "Spoiled fruit / waste (kg)")]:
        for i, (run_label, rec) in enumerate(runs.items()):
            vals = [sum(_sum(rec, d, metric, f) for d in _days(rec)) for f in fruits]
            xs = [x + (i - 0.5) * (width + 0.02) for x in range(len(fruits))]
            bars = ax.bar(xs, vals, width, color=SERIES[i], label=run_label)
            ax.bar_label(bars, fmt="%.0f", fontsize=8, color=TEXT, padding=2)
        ax.set_xticks(range(len(fruits)), fruits)
        ax.set_title(label, loc="left")
        ax.legend(loc="upper right")
    return _save(fig, path, title)


# ------------------------------------------------------------------ butterfly
def butterfly(rec_a, rec_b, buyers, path, title, markers=None, labels=("Run A", "Run B")):
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.5), sharex=True)
    days = _days(rec_a)
    for ax, buyer in zip(axes.flat, buyers):
        for i, (rec, label) in enumerate([(rec_a, labels[0]), (rec_b, labels[1])]):
            ys = [_sum(rec, d, f"delivered:{buyer}") for d in days]
            ax.plot(days, ys, color=SERIES[i], linewidth=2, marker="o", markersize=3, label=label)
        diff = sum(abs(_sum(rec_b, d, f"delivered:{buyer}") - _sum(rec_a, d, f"delivered:{buyer}"))
                   for d in days)
        ax.set_title(f"{buyer}  (total difference {diff:,.0f} kg)", loc="left", fontsize=10)
        ax.set_ylabel("Fruit delivered (kg/day)")
        _markers(ax, markers)
    axes.flat[0].legend(loc="lower left")
    for ax in axes[1]:
        ax.set_xlabel("Day")
    return _save(fig, path, title)


# ------------------------------------------------------------------ negotiation
def negotiations(rec, path, title, limit=3):
    convs = defaultdict(list)
    for n in rec.negotiations:
        convs[n["conversation"]].append(n)
    chosen = [c for c, steps in convs.items()
              if any(s["action"] == "agreed" and (s["round"] or 0) >= 2 for s in steps)][:limit]
    if not chosen:
        chosen = list(convs)[:limit]
    fig, axes = plt.subplots(1, len(chosen), figsize=(4.2 * len(chosen), 4), squeeze=False)
    for ax, conv in zip(axes[0], chosen):
        steps = convs[conv]
        buyer = [(s["round"], s["price"]) for s in steps if s["side"] == "buyer" and s["action"] == "propose"]
        farmer = [(s["round"], s["price"]) for s in steps if s["side"] == "farmer" and s["price"] is not None]
        farmer = [(max(r, 0), p) for r, p in farmer]
        ax.plot(*zip(*farmer), color=SERIES[1], linewidth=2, marker="o", label="Farmer asks")
        ax.plot(*zip(*buyer), color=SERIES[0], linewidth=2, marker="o", label="Supermarket offers")
        deal = [s for s in steps if s["action"] == "agreed"]
        if deal:
            ax.scatter([deal[-1]["round"]], [deal[-1]["price"]], s=120, color=SERIES[2], zorder=5,
                       label=f"Agreed Rs {deal[-1]['price']:.2f}")
        parts = conv.split("-")
        ax.set_title(f"{parts[2]} vs {parts[4]}\n{parts[5]} ({parts[6]})", loc="left", fontsize=9)
        ax.set_xlabel("Negotiation round")
        ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
        ax.set_ylabel("Price (Rs/kg, delivered)")
        ax.legend(fontsize=8, loc="best")
    return _save(fig, path, title)


# ------------------------------------------------------------------ communication
def communication(records, path, title):
    perf, mode = defaultdict(int), defaultdict(int)
    for r in records:
        perf[r["performative"]] += 1
        mode[r["mode"]] += 1
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    items = sorted(perf.items(), key=lambda x: x[1])
    bars = axes[0].barh([k for k, _ in items], [v for _, v in items], color=SERIES[0], height=0.6)
    axes[0].bar_label(bars, fontsize=8, padding=2, color=TEXT)
    axes[0].set_title("Messages by FIPA performative (speech act)", loc="left")
    items = sorted(mode.items(), key=lambda x: x[1])
    bars = axes[1].barh([k for k, _ in items], [v for _, v in items], color=SERIES[0], height=0.5)
    axes[1].bar_label(bars, fontsize=8, padding=2, color=TEXT)
    axes[1].set_title("Messages by communication mode", loc="left")
    for ax in axes:
        ax.grid(axis="y", visible=False)
    return _save(fig, path, title)


# ------------------------------------------------------------------ resilience
def service_level(runs, path, title, markers=None):
    """Percentage of customer demand met each day."""
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for i, (label, rec) in enumerate(runs.items()):
        days = _days(rec)
        ys = [100 * (1 - _sum(rec, d, "unmet:") / max(1, _sum(rec, d, "wanted:"))) for d in days]
        ax.plot(days, ys, color=SERIES[i], linewidth=2, marker="o", markersize=4, label=label)
    _markers(ax, markers)
    ax.set_ylim(0, 105)
    ax.set_xlabel("Day")
    ax.set_ylabel("Customer demand met (%)")
    ax.legend(loc="lower left")
    return _save(fig, path, title)


def lorry_trips(rec, lorries, path, title, split_day):
    """Average deliveries per day made by each lorry, before and after a breakdown."""
    days = _days(rec)
    early = [d for d in days if d < split_day]
    late = [d for d in days if d >= split_day]
    before = [round(sum(_sum(rec, d, f"trips:{lorry}") for d in early) / len(early), 1) for lorry in lorries]
    after = [round(sum(_sum(rec, d, f"trips:{lorry}") for d in late) / len(late), 1) for lorry in lorries]
    fig, ax = plt.subplots(figsize=(9, 4))
    xs = range(len(lorries))
    b1 = ax.bar([x - 0.2 for x in xs], before, 0.38, color=SERIES[0], label=f"Days 1-{split_day - 1}")
    b2 = ax.bar([x + 0.2 for x in xs], after, 0.38, color=SERIES[1], label=f"Day {split_day} onwards")
    ax.bar_label(b1, fontsize=8, color=TEXT, padding=2)
    ax.bar_label(b2, fontsize=8, color=TEXT, padding=2)
    ax.set_xticks(list(xs), lorries)
    ax.set_ylabel("Deliveries per day (average)")
    ax.legend(loc="upper left")
    return _save(fig, path, title)


# ------------------------------------------------------------------ simple per-day series
def daily_lines(series, path, title, ylabel, markers=None):
    """series: {label: (days, values)} on one axis (same unit)."""
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for i, (label, (days, ys)) in enumerate(series.items()):
        ax.plot(days, ys, color=SERIES[i], linewidth=2, marker="o", markersize=4, label=label)
    _markers(ax, markers)
    ax.set_xlabel("Day")
    ax.set_ylabel(ylabel)
    ax.legend(loc="upper left")
    return _save(fig, path, title)
