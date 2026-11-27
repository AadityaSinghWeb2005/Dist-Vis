"""
viz.py - matplotlib diagrams for the demo.
"""
import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

import algorithms as algo


def timeline_figure(n, log):
    """Space-time diagram for logical clocks."""
    fig, ax = plt.subplots(figsize=(10, 0.9 * n + 1.5))
    width = max(len(log), 1) + 1
    colors = {"local": "tab:blue", "send": "tab:orange", "receive": "tab:green"}

    for p in range(n):
        ax.hlines(p, 0, width, color="lightgray", zorder=1)
        ax.text(-0.3, p, f"P{p}", ha="right", va="center", fontweight="bold")

    for i, ev in enumerate(log):
        x, y = i + 1, ev["process"]
        ax.scatter(x, y, color=colors[ev["kind"]], s=140, zorder=3)
        ax.annotate(f"L={ev['lamport']}", (x, y), textcoords="offset points",
                    xytext=(0, 11), ha="center", fontsize=8)
        ax.annotate(f"#{i + 1}", (x, y), textcoords="offset points",
                    xytext=(0, -16), ha="center", fontsize=7, color="gray")

    for i, ev in enumerate(log):
        if ev["kind"] == "receive" and ev["link"] is not None:
            s = log[ev["link"]]
            ax.annotate("", xy=(i + 1, ev["process"]), xytext=(ev["link"] + 1, s["process"]),
                        arrowprops=dict(arrowstyle="->", color="tab:red", lw=1.3), zorder=2)

    ax.set_xlim(-1.2, width)
    ax.set_ylim(n - 0.4, -0.6)
    ax.set_yticks([])
    ax.set_xlabel("Real time  ->")
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    handles = [Line2D([0], [0], marker="o", color="w", markerfacecolor=c, markersize=9, label=k)
               for k, c in colors.items()]
    ax.legend(handles=handles, loc="upper right", ncol=3, fontsize=8, frameon=False,
              bbox_to_anchor=(1, 1.25))
    fig.tight_layout()
    return fig


def election_figure(alive, leader=None, initiator=None):
    """Nodes on a circle: green=alive, red=down, gold=leader."""
    ids = sorted(alive.keys())
    n = len(ids)
    fig, ax = plt.subplots(figsize=(4.5, 4.5))
    for k, i in enumerate(ids):
        ang = 2 * math.pi * k / n + math.pi / 2
        x, y = math.cos(ang), math.sin(ang)
        if leader is not None and i == leader:
            color = "gold"
        elif alive[i]:
            color = "tab:green"
        else:
            color = "tab:red"
        edge = "black" if (initiator is not None and i == initiator) else "white"
        ax.scatter(x, y, s=1400, color=color, edgecolor=edge, linewidth=3, zorder=3)
        ax.text(x, y, str(i), ha="center", va="center", fontsize=14, fontweight="bold", zorder=4)
        if leader is not None and i == leader:
            ax.text(x, y - 0.27, "LEADER", ha="center", fontsize=8, fontweight="bold")
    ax.set_xlim(-1.5, 1.5)
    ax.set_ylim(-1.5, 1.5)
    ax.set_aspect("equal")
    ax.axis("off")
    handles = [
        Line2D([0], [0], marker="o", color="w", markerfacecolor="tab:green", markersize=10, label="alive"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor="tab:red", markersize=10, label="down"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor="gold", markersize=10, label="leader"),
    ]
    ax.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=8)
    fig.tight_layout()
    return fig


def hash_ring_figure(nodes, vnodes, assignment):
    """Consistent-hash ring: big dots = (virtual) nodes, small dots = keys."""
    cmap = plt.get_cmap("tab10")
    color_of = {n: cmap(i % 10) for i, n in enumerate(nodes)}
    fig, ax = plt.subplots(figsize=(5.5, 5.5))
    theta = [t / 100 * 2 * math.pi for t in range(101)]
    ax.plot([math.cos(t) for t in theta], [math.sin(t) for t in theta], color="lightgray", lw=2)

    for h, n in algo.build_ring(nodes, vnodes):
        ang = 2 * math.pi * h / algo.RING_SIZE
        ax.scatter(math.cos(ang), math.sin(ang), s=130, color=color_of[n],
                   edgecolor="black", zorder=3)
    for k, n in assignment.items():
        ang = 2 * math.pi * algo.hash_key(k) / algo.RING_SIZE
        ax.scatter(0.85 * math.cos(ang), 0.85 * math.sin(ang), s=10, color=color_of[n], zorder=2)

    handles = [Line2D([0], [0], marker="o", color="w", markerfacecolor=color_of[n],
                      markersize=10, label=n) for n in nodes]
    ax.legend(handles=handles, loc="center", frameon=False, fontsize=8)
    ax.set_xlim(-1.2, 1.2)
    ax.set_ylim(-1.2, 1.2)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout()
    return fig
