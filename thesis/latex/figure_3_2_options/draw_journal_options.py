"""Render three original, schematic alternatives for thesis Figure 3.2."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyArrowPatch, Rectangle


OUT = Path(__file__).resolve().parent
INK = "#182429"
BLUE = "#235c70"
MUTED = "#4d5c63"
GRAY = "#859196"
RULE = "#ccd5d8"
PALE = "#eef3f4"

plt.rcParams.update({
    "font.family": "DejaVu Serif",
    "mathtext.fontset": "dejavuserif",
    "pdf.fonttype": 42,
})


def sheet():
    fig = plt.figure(figsize=(7.0, 3.35), facecolor="white")
    ax = fig.add_axes((0, 0, 1, 1), xlim=(0, 100), ylim=(0, 48))
    ax.set_axis_off()
    return fig, ax


def label(ax, x, y, text, size=11, *, align="left", color=INK, bold=False):
    ax.text(x, y, text, fontsize=size, ha=align, va="center", color=color,
            fontweight="semibold" if bold else "normal", linespacing=1.21)


def line(ax, start, end, *, color=RULE, width=0.75, dashed=False):
    ax.plot((start[0], end[0]), (start[1], end[1]), color=color, lw=width,
            ls=(0, (3, 2.4)) if dashed else "-", solid_capstyle="butt")


def arrow(ax, start, end, *, color=INK, dashed=False):
    ax.add_patch(FancyArrowPatch(
        start, end, arrowstyle="-|>", mutation_scale=10, linewidth=1.05,
        color=color, shrinkA=0, shrinkB=0, linestyle=(0, (3, 2.4)) if dashed else "-",
    ))


def dot(ax, x, y, *, color=BLUE, marker="o", size=19, hollow=False):
    ax.scatter([x], [y], s=size, marker=marker, edgecolors=color,
               facecolors="white" if hollow else color, linewidths=1.1, zorder=4)


def outputs(ax):
    line(ax, (4, 8.5), (96, 8.5))
    label(ax, 4, 4.5, "Outputs", 10.5, bold=True, color=BLUE)
    for x, text in ((27, "Allocation"), (45, "Payments"), (64, "Optimal value"),
                    (85, "Run statistics")):
        label(ax, x, 4.5, text, 10.5, align="center")


def timeline():
    fig, ax = sheet()
    label(ax, 4, 44, "(a)  Before bidding", 13, bold=True)
    label(ax, 46, 44, "(b)  After pools are fixed", 13, bold=True)
    line(ax, (4, 40.6), (37, 40.6))
    line(ax, (46, 40.6), (96, 40.6))

    # One event line, with bids entering only at the clearing milestone.
    arrow(ax, (4, 27), (96, 27), color=BLUE)
    for x in (19, 40, 66, 88):
        dot(ax, x, 27, marker="s" if x == 40 else "o",
            size=28 if x == 40 else 19, hollow=x != 40)
    label(ax, 19, 35.2, "Algorithm A", 11.5, align="center", bold=True)
    label(ax, 19, 31.8, "Local frontier", 10, align="center", color=MUTED)
    label(ax, 40, 35.2, "Pools fixed", 11.5, align="center", bold=True, color=BLUE)
    label(ax, 66, 35.2, "Exact allocation", 11.5, align="center", bold=True)
    label(ax, 88, 33.7, "Clarke–pivot\npayments", 11, align="center", bold=True)

    arrow(ax, (19, 18.7), (19, 25.5), color=MUTED, dashed=True)
    label(ax, 19, 15.8, "Public inputs", 10.8, align="center", bold=True)
    label(ax, 19, 12.2, "Orders · Drivers · Travel · Rules", 9.5, align="center", color=MUTED)
    arrow(ax, (66, 18.7), (66, 25.5), color=MUTED, dashed=True)
    label(ax, 66, 15.8, "Private bids", 10.8, align="center", bold=True)
    label(ax, 66, 12.2, "One per driver", 9.5, align="center", color=MUTED)
    outputs(ax)
    return fig


# A small illustrative route family. The retained routes are identical in both
# views. Coordinates convey topology only and do not measure distance or cost.
ROUTES = (
    ((0, 0), (4, 4), (11, 4), (16, 0)),
    ((0, 0), (4, -4), (11, -4), (16, 0)),
    ((0, 0), (4, 4), (8, 7), (13, 6), (16, 0)),
    ((0, 0), (4, -4), (8, -7), (13, -6), (16, 0)),
    ((0, 0), (4, 4), (11, -4), (16, 0)),
)


def route_panel(ax, x, y, *, candidates):
    if candidates:
        for route in ROUTES[2:]:
            ax.plot([x + px for px, _ in route], [y + py for _, py in route],
                    color=GRAY, lw=1.0, ls=(0, (3, 2.4)), zorder=1)
    for route in ROUTES[:2]:
        ax.plot([x + px for px, _ in route], [y + py for _, py in route],
                color=BLUE, lw=1.45, zorder=2)
        for px, py in route[1:-1]:
            dot(ax, x + px, y + py, size=13, hollow=True)
    dot(ax, x, y, color=INK, size=24, hollow=True)
    dot(ax, x + 16, y, color=INK, marker="s", size=21)


def route_sets():
    fig, ax = sheet()
    label(ax, 4, 44, "(a)  Build the pools", 13, bold=True)
    label(ax, 63, 44, "(b)  Clear the auction", 13, bold=True)
    line(ax, (4, 40.6), (57, 40.6))
    line(ax, (63, 40.6), (96, 40.6))
    label(ax, 4, 37.4, "Public inputs", 10.5, bold=True)
    label(ax, 21.5, 37.4, "Orders · Drivers · Travel · Rules", 9.6, color=MUTED)
    route_panel(ax, 5, 26.5, candidates=True)
    route_panel(ax, 40, 26.5, candidates=False)
    arrow(ax, (23.5, 26.5), (37.5, 26.5), color=BLUE)
    label(ax, 30.5, 30.2, "Algorithm A", 9.2, align="center", bold=True)
    label(ax, 30.5, 23.2, "Local frontier", 9, align="center", color=MUTED)
    label(ax, 13, 17.6, "Feasible routes", 10.4, align="center", bold=True)
    label(ax, 48, 17.6, "Fixed route pool", 10.4, align="center", bold=True, color=BLUE)
    line(ax, (4, 12.4), (8, 12.4), color=BLUE, width=1.4)
    label(ax, 9.6, 12.4, "Retained routes", 9.3, color=MUTED)
    line(ax, (27, 12.4), (31, 12.4), color=GRAY, width=1.05, dashed=True)
    label(ax, 32.6, 12.4, "Pruned routes", 9.3, color=MUTED)
    label(ax, 59, 12.4, "Illustrative", 8.8, align="right", color=MUTED)

    arrow(ax, (58.5, 26.5), (70, 26.5), color=BLUE)
    dot(ax, 73, 26.5, hollow=True, size=23)
    arrow(ax, (73, 34.2), (73, 28.3), color=MUTED, dashed=True)
    label(ax, 73, 37.4, "Private bids", 10.5, align="center", bold=True)
    arrow(ax, (76, 26.5), (88.2, 26.5), color=BLUE)
    dot(ax, 91, 26.5, hollow=True, size=23)
    label(ax, 73, 20.8, "Exact\nallocation", 10.6, align="center", bold=True)
    label(ax, 91, 20.8, "Clarke–pivot\npayments", 10.6, align="center", bold=True)
    outputs(ax)
    return fig


def clearing():
    fig, ax = sheet()
    label(ax, 4, 44, "(a)  Fix the route pools", 13, bold=True)
    label(ax, 45, 44, "(b)  Compare exact solves", 13, bold=True)
    line(ax, (4, 40.6), (39, 40.6))
    line(ax, (45, 40.6), (96, 40.6))
    label(ax, 4, 35.3, "Public inputs", 10.8, bold=True)
    label(ax, 4, 32.0, "Orders · Drivers · Travel · Rules", 9.5, color=MUTED)
    arrow(ax, (5, 30.3), (5, 27.8), color=MUTED, dashed=True)
    label(ax, 4, 24.8, "Algorithm A", 10.8, bold=True)
    label(ax, 4, 21.5, "Local frontier", 9.5, color=MUTED)
    arrow(ax, (21.4, 24.8), (36.4, 24.8), color=BLUE)
    label(ax, 28.9, 27.4, "Pools fixed", 9.8, align="center", bold=True, color=BLUE)
    dot(ax, 39, 24.8, marker="s", size=28)

    label(ax, 51.0, 35.9, "Private bids", 10.5, align="center", bold=True)
    arrow(ax, (51.0, 32.8), (51.0, 26.3), color=MUTED, dashed=True)
    line(ax, (40.2, 24.8), (57, 24.8), color=BLUE, width=1.05)
    dot(ax, 51.0, 24.8, size=17, hollow=True)
    line(ax, (57, 19.6), (57, 33.2), color=BLUE, width=1.05)
    arrow(ax, (57, 33.2), (60.6, 33.2), color=BLUE)
    arrow(ax, (57, 19.6), (60.6, 19.6), color=BLUE)
    ax.add_patch(Rectangle((62, 28.3), 21, 9.8, facecolor=PALE, linewidth=0))
    ax.add_patch(Rectangle((62, 14.7), 21, 9.8, facecolor=PALE, linewidth=0))
    label(ax, 72.5, 34.6, "All drivers", 10.8, align="center", bold=True)
    label(ax, 72.5, 31.3, "Exact allocation", 9.6, align="center", color=MUTED)
    label(ax, 72.5, 21.0, "Without winner $i$", 10.3, align="center", bold=True)
    label(ax, 72.5, 17.7, "One re-solve per winner", 8.3, align="center", color=MUTED)
    arrow(ax, (72.5, 28.3), (72.5, 24.5), color=MUTED, dashed=True)
    label(ax, 74.2, 26.4, "Winners", 8.5, color=MUTED)
    line(ax, (83, 33.2), (86.2, 33.2), color=BLUE, width=1.05)
    line(ax, (83, 19.6), (86.2, 19.6), color=BLUE, width=1.05)
    line(ax, (86.2, 19.6), (86.2, 33.2), color=BLUE, width=1.05)
    arrow(ax, (86.2, 26.4), (89, 26.4), color=BLUE)
    label(ax, 92.8, 22.1, "Clarke–pivot\npayments", 8.8, align="center", bold=True)
    outputs(ax)
    return fig


if __name__ == "__main__":
    designs = [
        ("A_timeline", timeline),
        ("B_route_sets", route_sets),
        ("C_exact_solves", clearing),
    ]
    with PdfPages(OUT / "journal_style_options.pdf") as comparison:
        for name, draw in designs:
            figure = draw()
            comparison.savefig(figure)
            figure.savefig(OUT / f"{name}.pdf")
            figure.savefig(OUT / f"{name}.png", dpi=260)
            plt.close(figure)
