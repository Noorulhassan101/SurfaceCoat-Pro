"""
Matplotlib charts used in the GUI and in the PDF report.

Every function returns a ``matplotlib.figure.Figure``.  The GUI embeds it in
the window; the report saves it as a PNG.

Design rules: one blue for single-series bars, thin marks, hairline grid,
values readable from the tables beside each chart.  Bars based on
illustrative data are drawn lighter and hatched, so the data label is
visible without relying on color alone.
"""

import numpy as np
from matplotlib.figure import Figure
from matplotlib.patches import Patch

from core.material import ILLUSTRATIVE
from core.optimization import CRITERIA
from core.wear import PA_PER_HV
from gui.theme import CHART

FONT = "Segoe UI"
CRITERION_NAMES = {"corrosion": "Corrosion resistance", "wear": "Wear resistance",
                   "cost": "Cost"}


def _figure(mode="light", size=(6.4, 3.6)):
    colors = CHART[mode]
    fig = Figure(figsize=size, dpi=100, facecolor=colors["surface"])
    ax = fig.add_subplot(111)
    ax.set_facecolor(colors["surface"])
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(colors["axis"])
    ax.tick_params(colors=colors["muted"], labelsize=9, length=0)
    for label in ax.get_xticklabels() + ax.get_yticklabels():
        label.set_fontfamily(FONT)
    ax.grid(axis="x", color=colors["grid"], linewidth=0.8)
    ax.set_axisbelow(True)
    return fig, ax, colors


def _titles(ax, colors, title, subtitle=None, xlabel=None):
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold",
                 color=colors["text"], fontfamily=FONT, pad=22 if subtitle else 10)
    if subtitle:
        ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=9,
                color=colors["muted"], fontfamily=FONT)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=9, color=colors["muted"], fontfamily=FONT)


def _labelled_bars(ax, colors, names, values, labels):
    """Horizontal bars: solid for measured/published, hatched for illustrative."""
    blue = colors["series"][0]
    y = np.arange(len(names))
    for yi, value, label in zip(y, values, labels):
        illustrative = label == ILLUSTRATIVE
        ax.barh(yi, value, height=0.6, color=blue, alpha=0.45 if illustrative else 1.0,
                hatch="////" if illustrative else None, edgecolor=blue, linewidth=0)
    ax.set_yticks(y, names)
    ax.invert_yaxis()
    for tick in ax.get_yticklabels():
        tick.set_color(colors["text"])
        tick.set_fontfamily(FONT)
    present = set(labels)
    if len(present) > 1 or ILLUSTRATIVE in present:
        handles = [Patch(facecolor=blue, label="Published / experimental")]
        handles.append(Patch(facecolor=blue, alpha=0.45, hatch="////", edgecolor=blue,
                             linewidth=0, label="Illustrative"))
        # Legend below the x-axis title so it never covers the bars.
        legend = ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.2),
                           ncol=2, fontsize=8, frameon=False)
        for text in legend.get_texts():
            text.set_color(colors["muted"])


def _empty(ax, colors, message):
    ax.text(0.5, 0.5, message, ha="center", va="center", transform=ax.transAxes,
            fontsize=10, color=colors["muted"], fontfamily=FONT)
    ax.set_xticks([])
    ax.set_yticks([])


# --- 1. hardness --------------------------------------------------------------------
def hardness_chart(coatings, mode="light"):
    fig, ax, colors = _figure(mode)
    data = sorted(((c.name, c.hardness.value, c.hardness.data_type)
                   for c in coatings if c.hardness), key=lambda d: d[1], reverse=True)
    _titles(ax, colors, "Hardness comparison", "Vickers hardness, higher is harder",
            "Hardness (HV)")
    if not data:
        _empty(ax, colors, "No hardness data available")
    else:
        names, values, labels = zip(*data)
        _labelled_bars(ax, colors, names, values, labels)
    fig.tight_layout()
    return fig


# --- 2. corrosion rate -------------------------------------------------------------
def corrosion_data(coatings, environment, user_data=None):
    """(name, rate mm/year, data label) for coatings with data in an environment."""
    user_data = user_data or {}
    rows = []
    for c in coatings:
        user = user_data.get(c.name, {}).get("corrosion")
        prop = user if user is not None else c.corrosion_rate(environment)
        if prop is not None:
            rows.append((c.name, prop.value, prop.data_type))
    return sorted(rows, key=lambda r: r[1])


def corrosion_chart(coatings, environment, user_data=None, mode="light"):
    fig, ax, colors = _figure(mode)
    data = corrosion_data(coatings, environment, user_data)
    missing = len(coatings) - len(data)
    subtitle = f"{environment} environment, lower is better"
    if missing:
        subtitle += f" ({missing} coatings have no comparable data)"
    _titles(ax, colors, "Corrosion rate comparison", subtitle, "Corrosion rate (mm/year)")
    if not data:
        _empty(ax, colors, f"No corrosion data for the {environment} environment")
    else:
        names, values, labels = zip(*data)
        _labelled_bars(ax, colors, names, values, labels)
    fig.tight_layout()
    return fig


# --- 3. wear performance -----------------------------------------------------------
def wear_data(coatings, load_n, distance_m, user_data=None):
    """(name, Archard wear volume mm3, data label) at a common load and distance."""
    user_data = user_data or {}
    rows = []
    for c in coatings:
        k = user_data.get(c.name, {}).get("wear_coefficient") or c.wear_coefficient
        if k is None or c.hardness is None:
            continue
        volume_mm3 = k.value * load_n * distance_m / (c.hardness.value * PA_PER_HV) * 1e9
        label = ILLUSTRATIVE if ILLUSTRATIVE in (k.data_type, c.hardness.data_type) else k.data_type
        rows.append((c.name, volume_mm3, label))
    return sorted(rows, key=lambda r: r[1])


def wear_chart(coatings, load_n=10.0, distance_m=1000.0, user_data=None, mode="light"):
    fig, ax, colors = _figure(mode)
    data = wear_data(coatings, load_n, distance_m, user_data)
    _titles(ax, colors, "Wear performance comparison",
            f"Archard wear volume at {load_n:g} N over {distance_m:g} m, lower is better "
            "(log scale)", "Wear volume (mm³)")
    if not data:
        _empty(ax, colors, "No wear data available")
    else:
        names, values, labels = zip(*data)
        _labelled_bars(ax, colors, names, values, labels)
        ax.set_xscale("log")
        ax.tick_params(axis="x", which="minor", length=0)
    fig.tight_layout()
    return fig


# --- 4. thickness vs cost -----------------------------------------------------------
def thickness_cost_chart(thickness_um, cost_rs, coating_name, selected_um=None,
                         selected_cost=None, mode="light"):
    fig, ax, colors = _figure(mode)
    blue = colors["series"][0]
    ax.grid(axis="y", color=colors["grid"], linewidth=0.8)
    ax.plot(thickness_um, cost_rs, color=blue, linewidth=2)
    if selected_um is not None and selected_cost is not None:
        ax.plot([selected_um], [selected_cost], "o", markersize=8, color=blue,
                markeredgecolor=colors["surface"], markeredgewidth=2)
        ax.annotate(f"{selected_um:g} µm: Rs {selected_cost:,.0f}",
                    (selected_um, selected_cost), xytext=(8, -14),
                    textcoords="offset points", fontsize=9, color=colors["text"],
                    fontfamily=FONT)
    ax.set_ylim(bottom=0)
    ax.set_ylabel("Material cost (Rs)", fontsize=9, color=colors["muted"], fontfamily=FONT)
    _titles(ax, colors, f"Thickness vs estimated cost: {coating_name}",
            "Across the typical thickness range, coating material only",
            "Thickness (µm)")
    fig.tight_layout()
    return fig


# --- 5. optimization scores ---------------------------------------------------------
def score_chart(ranking, weights, mode="light"):
    """Stacked bars: each segment is weight x criterion score."""
    fig, ax, colors = _figure(mode, size=(6.4, max(2.6, 0.5 * len(ranking) + 1.6)))
    _titles(ax, colors, "Overall optimization scores",
            "Weighted score out of 100, split by criterion", "Weighted score")
    if ranking is None or ranking.empty:
        _empty(ax, colors, "No coatings could be ranked")
        fig.tight_layout()
        return fig

    names = list(ranking["Coating"])
    y = np.arange(len(names))
    left = np.zeros(len(names))
    handles = []
    for i, name in enumerate(CRITERIA):
        if weights[name] <= 0:
            continue
        part = weights[name] * ranking[f"{name}_score"].to_numpy()
        ax.barh(y, part, left=left, height=0.6, color=colors["series"][i],
                edgecolor=colors["surface"], linewidth=2)
        left += part
        handles.append(Patch(facecolor=colors["series"][i],
                             label=f"{CRITERION_NAMES[name]} ({weights[name]:.0%})"))
    for yi, total in zip(y, left):
        ax.text(total + 1.5, yi, f"{total:.1f}", va="center", fontsize=9,
                color=colors["text"], fontfamily=FONT)
    ax.set_yticks(y, names)
    ax.invert_yaxis()
    for tick in ax.get_yticklabels():
        tick.set_color(colors["text"])
    ax.set_xlim(0, 110)
    legend = ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.18),
                       ncol=len(handles), fontsize=8, frameon=False)
    for text in legend.get_texts():
        text.set_color(colors["muted"])
    fig.tight_layout()
    return fig
