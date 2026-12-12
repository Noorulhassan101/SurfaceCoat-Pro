"""
Matplotlib charts used in the GUI and in the PDF report.

Every function returns a ``matplotlib.figure.Figure``.  The GUI embeds it in
the window (hovering a bar shows its value); the report saves it as a PNG.

Encoding:
- bar colour = coating category (metallic blue, alloy gold, ceramic teal),
  the same colours as the coating tiles;
- hatched, lighter bars = illustrative data (the label is never colour alone);
- thin marks, hairline grid, and every value is also listed in a table.
"""

import numpy as np
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter
from matplotlib.patches import Patch

from core.material import ILLUSTRATIVE
from core.optimization import CRITERIA
from core.wear import PA_PER_HV
from gui.theme import CHART

# Bahnschrift first; Segoe UI fills in glyphs it lacks (sub/superscripts).
FONT = ["Bahnschrift", "Segoe UI", "DejaVu Sans"]
CATEGORIES = ("Metallic", "Alloy", "Ceramic")
CRITERION_NAMES = {"corrosion": "Corrosion resistance", "wear": "Wear resistance",
                   "cost": "Cost"}


def _figure(mode="light", size=(6.6, 3.7)):
    colors = CHART[mode]
    fig = Figure(figsize=size, dpi=100, facecolor=colors["surface"])
    fig.hover_targets = []
    fig.tip_colors = (colors["text"], colors["surface"])
    ax = fig.add_subplot(111)
    ax.set_facecolor(colors["surface"])
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(colors["axis"])
    ax.tick_params(colors=colors["muted"], labelsize=9, length=0)
    ax.grid(axis="x", color=colors["grid"], linewidth=0.8)
    ax.set_axisbelow(True)
    return fig, ax, colors


def _style_ticks(ax, colors):
    for tick in ax.get_xticklabels():
        tick.set_fontfamily(FONT)
    for tick in ax.get_yticklabels():
        tick.set_fontfamily(FONT)
        tick.set_color(colors["text"])


def _titles(ax, colors, title, subtitle=None, xlabel=None):
    ax.set_title(title.upper(), loc="left", fontsize=11, color=colors["text"],
                 fontfamily=FONT, fontweight="bold", pad=24 if subtitle else 10)
    if subtitle:
        ax.text(0, 1.03, subtitle, transform=ax.transAxes, fontsize=9,
                color=colors["muted"], fontfamily=FONT)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=9, color=colors["muted"], fontfamily=FONT)


def _legend(ax, colors, handles):
    legend = ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.2),
                       ncol=len(handles), fontsize=8, frameon=False,
                       prop={"family": FONT, "size": 8})
    for text in legend.get_texts():
        text.set_color(colors["muted"])


def _category_bars(fig, ax, colors, rows, unit):
    """
    Horizontal bars, one per coating.
    rows: (name, value, data label, category)
    """
    y = np.arange(len(rows))
    for yi, (name, value, data_label, category) in zip(y, rows):
        color = colors["category"][category]
        illustrative = data_label == ILLUSTRATIVE
        bar = ax.barh(yi, value, height=0.62, color=color, alpha=0.5 if illustrative else 1.0,
                      hatch="////" if illustrative else None, edgecolor=color, linewidth=0)[0]
        fig.hover_targets.append((bar, f"{name}  ({category.lower()})\n{value:.4g} {unit}\n{data_label} data"))
    ax.set_yticks(y, [r[0] for r in rows])
    ax.invert_yaxis()
    _style_ticks(ax, colors)

    present = [c for c in CATEGORIES if any(r[3] == c for r in rows)]
    handles = [Patch(facecolor=colors["category"][c], label=c) for c in present]
    if any(r[2] == ILLUSTRATIVE for r in rows):
        handles.append(Patch(facecolor=colors["muted"], alpha=0.5, hatch="////",
                             edgecolor=colors["muted"], linewidth=0, label="Illustrative data"))
    _legend(ax, colors, handles)


def _empty(ax, colors, message):
    ax.text(0.5, 0.5, message, ha="center", va="center", transform=ax.transAxes,
            fontsize=10, color=colors["muted"], fontfamily=FONT)
    ax.set_xticks([])
    ax.set_yticks([])


# --- 1. hardness --------------------------------------------------------------------------
def hardness_chart(coatings, mode="light"):
    fig, ax, colors = _figure(mode)
    rows = sorted(((c.name, c.hardness.value, c.hardness.data_type, c.category)
                   for c in coatings if c.hardness), key=lambda r: r[1], reverse=True)
    _titles(ax, colors, "Hardness comparison", "Vickers hardness, higher is harder",
            "Hardness (HV)")
    if rows:
        _category_bars(fig, ax, colors, rows, "HV")
    else:
        _empty(ax, colors, "No hardness data available")
    fig.tight_layout()
    return fig


# --- 2. corrosion rate -----------------------------------------------------------------------
def corrosion_data(coatings, environment, user_data=None):
    """(name, rate mm/year, data label, category) for coatings with data."""
    user_data = user_data or {}
    rows = []
    for c in coatings:
        user = user_data.get(c.name, {}).get("corrosion")
        prop = user if user is not None else c.corrosion_rate(environment)
        if prop is not None:
            rows.append((c.name, prop.value, prop.data_type, c.category))
    return sorted(rows, key=lambda r: r[1])


def corrosion_chart(coatings, environment, user_data=None, mode="light"):
    fig, ax, colors = _figure(mode)
    rows = corrosion_data(coatings, environment, user_data)
    missing = len(coatings) - len(rows)
    subtitle = f"{environment} environment, lower is better"
    if missing:
        subtitle += f"  ·  {missing} coatings have no comparable data"
    _titles(ax, colors, "Corrosion rate comparison", subtitle, "Corrosion rate (mm/year)")
    if rows:
        _category_bars(fig, ax, colors, rows, "mm/year")
    else:
        _empty(ax, colors, f"No corrosion data for the {environment} environment")
    fig.tight_layout()
    return fig


# --- 3. wear performance -----------------------------------------------------------------------
def wear_data(coatings, load_n, distance_m, user_data=None):
    """(name, Archard wear volume mm3, data label, category) at common conditions."""
    user_data = user_data or {}
    rows = []
    for c in coatings:
        k = user_data.get(c.name, {}).get("wear_coefficient") or c.wear_coefficient
        if k is None or c.hardness is None:
            continue
        volume = k.value * load_n * distance_m / (c.hardness.value * PA_PER_HV) * 1e9
        data_label = ILLUSTRATIVE if ILLUSTRATIVE in (k.data_type, c.hardness.data_type) else k.data_type
        rows.append((c.name, volume, data_label, c.category))
    return sorted(rows, key=lambda r: r[1])


def wear_chart(coatings, load_n=10.0, distance_m=1000.0, user_data=None, mode="light"):
    fig, ax, colors = _figure(mode)
    rows = wear_data(coatings, load_n, distance_m, user_data)
    _titles(ax, colors, "Wear performance comparison",
            f"Archard wear volume at {load_n:g} N over {distance_m:g} m, lower is better (log scale)",
            "Wear volume (mm³)")
    if rows:
        _category_bars(fig, ax, colors, rows, "mm³")
        ax.set_xscale("log")
        ax.tick_params(axis="x", which="minor", length=0)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _pos: f"{v:g}"))
        _style_ticks(ax, colors)
    else:
        _empty(ax, colors, "No wear data available")
    fig.tight_layout()
    return fig


# --- 4. thickness vs cost -----------------------------------------------------------------------
def thickness_cost_chart(thickness_um, cost_rs, coating_name, selected_um=None,
                         selected_cost=None, mode="light", category=None):
    fig, ax, colors = _figure(mode)
    line_color = colors["category"].get(category, colors["accent"])
    ax.grid(axis="y", color=colors["grid"], linewidth=0.8)
    ax.plot(thickness_um, cost_rs, color=line_color, linewidth=2)
    if selected_um is not None and selected_cost is not None:
        point = ax.plot([selected_um], [selected_cost], "o", markersize=9, color=colors["accent"],
                        markeredgecolor=colors["surface"], markeredgewidth=2)[0]
        point.set_pickradius(10)
        fig.hover_targets.append((point, f"{selected_um:g} µm\nRs {selected_cost:,.2f}"))
        ax.annotate(f"{selected_um:g} µm  →  Rs {selected_cost:,.0f}",
                    (selected_um, selected_cost), xytext=(10, -16), textcoords="offset points",
                    fontsize=9, color=colors["text"], fontfamily=FONT)
    ax.set_ylim(bottom=0)
    ax.set_ylabel("Material cost (Rs)", fontsize=9, color=colors["muted"], fontfamily=FONT)
    _titles(ax, colors, f"Thickness vs estimated cost · {coating_name}",
            "Across the typical thickness range, coating material only", "Thickness (µm)")
    _style_ticks(ax, colors)
    fig.tight_layout()
    return fig


# --- 5. optimization scores ------------------------------------------------------------------
def score_chart(ranking, weights, mode="light"):
    """Stacked bars: each segment is weight x criterion score."""
    rows = 0 if ranking is None else len(ranking)
    fig, ax, colors = _figure(mode, size=(6.6, max(2.8, 0.5 * rows + 1.7)))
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
        scores = ranking[f"{name}_score"].to_numpy()
        part = weights[name] * scores
        bars = ax.barh(y, part, left=left, height=0.62, color=colors["criteria"][i],
                       edgecolor=colors["surface"], linewidth=2)
        for bar, coating, p, sc in zip(bars, names, part, scores):
            fig.hover_targets.append(
                (bar, f"{coating}\n{CRITERION_NAMES[name]}: {p:.1f} pts\n"
                      f"score {sc:.0f} × weight {weights[name]:.0%}"))
        left += part
        handles.append(Patch(facecolor=colors["criteria"][i],
                             label=f"{CRITERION_NAMES[name]} ({weights[name]:.0%})"))
    for yi, total in zip(y, left):
        ax.text(total + 1.5, yi, f"{total:.1f}", va="center", fontsize=9,
                color=colors["text"], fontfamily=FONT)
    ax.set_yticks(y, names)
    ax.invert_yaxis()
    ax.set_xlim(0, 110)
    _style_ticks(ax, colors)
    _legend(ax, colors, handles)
    fig.tight_layout()
    return fig
