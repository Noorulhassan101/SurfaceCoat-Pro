"""
Design tokens for the whole application (colors, fonts, spacing).

Visual language: a materials-engineering workbench.
- Graphite and steel surfaces, like lab instruments and machined metal.
- A molten-metal orange accent (the colour of steel at forging temperature).
- Bahnschrift, Windows' DIN-style industrial typeface, for all text, and
  Cascadia Mono for numeric readouts, like an instrument display.
- Coatings are colour-coded by category, as in a periodic table:
  metallic = steel blue, alloy = brass gold, ceramic = teal.

Colors are (light, dark) pairs; CustomTkinter switches them automatically.
"""

import tkinter.font as tkfont
from tkinter import ttk

import customtkinter as ctk

# --- surfaces -----------------------------------------------------------------------
WINDOW = ("#E9ECEF", "#101214")
CARD = ("#FFFFFF", "#181B1F")
BORDER = ("#D5DAE0", "#2A2F36")
FIELD = ("#F1F3F5", "#22262B")
FIELD_BORDER = ("#C9CFD6", "#363C44")
SELECTED_ROW = ("#FBE3D3", "#3A2617")
STRIPE = ("#F6F7F9", "#1C1F24")

# Sidebar stays dark in both modes, like an instrument panel.
SIDEBAR = ("#16191D", "#0A0B0D")
SIDEBAR_TEXT = ("#C9CED4", "#C9CED4")
SIDEBAR_MUTED = ("#7D858F", "#6B737C")
SIDEBAR_HOVER = ("#232830", "#16191D")

# --- text and accent ------------------------------------------------------------------
TEXT = ("#14171A", "#E7E9EC")
TEXT_SECONDARY = ("#5A626C", "#8D96A0")
ACCENT = ("#C94F0A", "#FF7A1A")         # molten orange
ACCENT_HOVER = ("#A9420A", "#FF9447")
ON_ACCENT = ("#FFFFFF", "#111111")      # text on accent buttons (contrast >= 4.5)
SUCCESS = ("#1E7A3A", "#3DD68C")
WARNING = ("#A85A00", "#FFB547")
ERROR = ("#C0262D", "#FF6B6B")

# --- materials colour coding (validated for colour-blind readers) ---------------------
CATEGORY = {
    "Metallic": ("#257DE0", "#338CED"),
    "Alloy": ("#F2A600", "#D28E05"),
    "Ceramic": ("#00B894", "#00A888"),
}
CATEGORY_CODE = {"Metallic": "MET", "Alloy": "ALY", "Ceramic": "CER"}

# Chemical symbols shown on the coating tiles.
SYMBOLS = {
    "Zinc": "Zn", "Nickel": "Ni", "Chromium": "Cr", "Zinc-Nickel": "Zn-Ni",
    "Ni-Cr": "Ni-Cr", "Alumina": "Al\u2082O\u2083", "Zirconia": "ZrO\u2082",
    "TiN": "TiN", "CrN": "CrN", "WC-Co": "WC-Co",
}

# Chart colours per mode.  "category" follows CATEGORY; "criteria" colours the
# three optimization criteria (corrosion, wear, cost).
CHART = {
    "light": {"surface": "#FFFFFF", "text": "#14171A", "muted": "#5A626C",
              "grid": "#E4E7EB", "axis": "#C2C8CF",
              "category": {k: v[0] for k, v in CATEGORY.items()},
              "criteria": ["#6A4CE2", "#EE7FAC", "#008A17"],
              "accent": "#C94F0A"},
    "dark": {"surface": "#181B1F", "text": "#E7E9EC", "muted": "#8D96A0",
             "grid": "#2A2F36", "axis": "#474E57",
             "category": {k: v[1] for k, v in CATEGORY.items()},
             "criteria": ["#9887EF", "#E24D8B", "#0AAC23"],
             "accent": "#FF7A1A"},
}

# --- spacing (8-point grid) -------------------------------------------------------------
XS, S, M, L, XL = 4, 8, 16, 24, 32
RADIUS = 6           # panels: slightly rounded, machined look
CONTROL_RADIUS = 4
CONTROL_HEIGHT = 32
SIDEBAR_WIDTH = 232

# --- fonts ---------------------------------------------------------------------------
UI_FAMILY = "Bahnschrift"
UI_BOLD = "Bahnschrift SemiBold"
UI_CONDENSED = "Bahnschrift SemiBold SemiConden"
MONO_FAMILY = "Cascadia Mono"
MONO_BOLD = "Cascadia Mono SemiBold"
FONT_FILE = r"C:\Windows\Fonts\bahnschrift.ttf"   # used for drawn graphics

_available = None


def _family(name, fallback):
    global _available
    if _available is None:
        _available = set(tkfont.families())
    return name if name in _available else fallback


def font(size=13, bold=False):
    if bold:
        family = _family(UI_BOLD, "Segoe UI")
        # The fallback font has no separate bold family, so ask for bold weight.
        weight = "normal" if family == UI_BOLD else "bold"
        return ctk.CTkFont(family=family, size=size, weight=weight)
    return ctk.CTkFont(family=_family(UI_FAMILY, "Segoe UI"), size=size)


def mono(size=13, bold=False):
    family = _family(MONO_BOLD if bold else MONO_FAMILY, "Consolas")
    return ctk.CTkFont(family=family, size=size)


def eyebrow():
    """Small uppercase section label, e.g. '01  SELECTION'."""
    return ctk.CTkFont(family=_family(UI_CONDENSED, "Segoe UI"), size=11)


def large_title():
    return font(30, bold=True)


def title():
    return font(20, bold=True)


def headline():
    return font(15, bold=True)


def body():
    return font(13)


def caption():
    return font(11)


def mode():
    """'light' or 'dark', the mode currently shown."""
    return "dark" if ctk.get_appearance_mode() == "Dark" else "light"


def pick(pair):
    """The colour of a (light, dark) pair for the current mode."""
    return pair[1] if mode() == "dark" else pair[0]


def style_tables(root):
    """Style ttk.Treeview tables like an engineering datasheet (call on mode change)."""
    style = ttk.Style(root)
    style.theme_use("clam")
    ui = _family(UI_FAMILY, "Segoe UI")
    bold = _family(UI_CONDENSED, "Segoe UI")
    style.configure("Data.Treeview",
                    background=pick(CARD), fieldbackground=pick(CARD),
                    foreground=pick(TEXT), rowheight=28, borderwidth=0,
                    relief="flat", font=(ui, 10))
    style.map("Data.Treeview",
              background=[("selected", pick(SELECTED_ROW))],
              foreground=[("selected", pick(TEXT))])
    style.configure("Data.Treeview.Heading",
                    background=pick(FIELD), foreground=pick(TEXT_SECONDARY),
                    relief="flat", borderwidth=0, font=(bold, 9), padding=(6, 6))
    style.map("Data.Treeview.Heading", background=[("active", pick(BORDER))])
    style.layout("Data.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
