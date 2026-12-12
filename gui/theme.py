"""
Design tokens for the whole application (colors, fonts, spacing).

The look follows Apple's Human Interface Guidelines: neutral backgrounds,
white rounded cards, one blue accent, clear type hierarchy, spacing on an
8-point grid, and matching light and dark modes.  San Francisco is only
licensed for Apple platforms, so Windows' Segoe UI Variable is used instead.

Colors are (light, dark) pairs, which CustomTkinter switches automatically.
"""

import tkinter.font as tkfont
from tkinter import ttk

import customtkinter as ctk

# --- colors ---------------------------------------------------------------------
WINDOW = ("#F5F5F7", "#111113")       # page background
SIDEBAR = ("#E8E8ED", "#18181A")
CARD = ("#FFFFFF", "#1C1C1E")         # cards (also the chart surface)
FIELD = ("#F2F2F7", "#2C2C2E")        # input fields, inactive segments
SEPARATOR = ("#D2D2D7", "#38383A")
TEXT = ("#1D1D1F", "#F5F5F7")
TEXT_SECONDARY = ("#6E6E73", "#98989D")
ACCENT = ("#007AFF", "#0A84FF")       # Apple system blue
ACCENT_HOVER = ("#0062CC", "#409CFF")
SELECTED_ROW = ("#E5F0FF", "#1F3A5F")
SUCCESS = ("#248A3D", "#30D158")
WARNING = ("#C93400", "#FF9F0A")
ERROR = ("#D70015", "#FF453A")

# Chart colors (validated categorical palette, slots 1-3).
CHART = {
    "light": {"surface": "#FFFFFF", "text": "#1D1D1F", "muted": "#6E6E73",
              "grid": "#E7E7E7", "axis": "#C2C2C2",
              "series": ["#257DE0", "#F47230", "#00B894"]},
    "dark": {"surface": "#1C1C1E", "text": "#F5F5F7", "muted": "#98989D",
             "grid": "#303030", "axis": "#474747",
             "series": ["#338CED", "#E76624", "#00A888"]},
}

# --- spacing (8-point grid) ---------------------------------------------------------
XS, S, M, L, XL = 4, 8, 16, 24, 32
RADIUS = 12          # cards
CONTROL_RADIUS = 8   # buttons, fields
CONTROL_HEIGHT = 32
SIDEBAR_WIDTH = 220

# --- fonts ------------------------------------------------------------------------
_family_cache = {}


def _family(preferred, fallback="Segoe UI"):
    """Use the preferred font if installed, otherwise the fallback."""
    if preferred not in _family_cache:
        available = set(tkfont.families())
        _family_cache[preferred] = preferred if preferred in available else fallback
    return _family_cache[preferred]


def font(size=13, weight="normal", display=False):
    family = _family("Segoe UI Variable Display" if display else "Segoe UI Variable Text")
    return ctk.CTkFont(family=family, size=size, weight=weight)


# Type scale (points).
def large_title():
    return font(28, "bold", display=True)


def title():
    return font(20, "bold", display=True)


def headline():
    return font(15, "bold")


def body():
    return font(13)


def caption():
    return font(11)


def mode():
    """'light' or 'dark', the mode currently shown."""
    return "dark" if ctk.get_appearance_mode() == "Dark" else "light"


def pick(pair):
    """The color of a (light, dark) pair for the current mode."""
    return pair[1] if mode() == "dark" else pair[0]


def style_tables(root):
    """Style ttk.Treeview tables to match the current mode (call on mode change)."""
    style = ttk.Style(root)
    style.theme_use("clam")
    family = _family("Segoe UI Variable Text")
    style.configure("Apple.Treeview",
                    background=pick(CARD), fieldbackground=pick(CARD),
                    foreground=pick(TEXT), rowheight=30, borderwidth=0,
                    relief="flat", font=(family, 10))
    style.map("Apple.Treeview",
              background=[("selected", pick(SELECTED_ROW))],
              foreground=[("selected", pick(TEXT))])
    style.configure("Apple.Treeview.Heading",
                    background=pick(CARD), foreground=pick(TEXT_SECONDARY),
                    relief="flat", borderwidth=0, font=(family, 9, "bold"),
                    padding=(6, 6))
    style.map("Apple.Treeview.Heading", background=[("active", pick(FIELD))])
    style.layout("Apple.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
