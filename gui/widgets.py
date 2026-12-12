"""
Reusable widgets so every page shares one visual language: panels,
formula plates, numeric readouts, coating tiles, datasheet tables, form rows,
embedded interactive charts and inline status messages.
"""

from tkinter import ttk

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from gui import theme as t


# --- text -------------------------------------------------------------------------
def label(master, text, secondary=False, font=None, **kwargs):
    return ctk.CTkLabel(master, text=text, font=font or t.body(),
                        text_color=t.TEXT_SECONDARY if secondary else t.TEXT,
                        anchor="w", justify="left", **kwargs)


def eyebrow(master, text, accent=False):
    """Small uppercase label used above headings and values."""
    return ctk.CTkLabel(master, text=text.upper(), font=t.eyebrow(),
                        text_color=t.ACCENT if accent else t.TEXT_SECONDARY, anchor="w")


def page_header(master, code, title, subtitle=""):
    """Page title block: '02 / ANALYSIS' eyebrow, large title, subtitle."""
    frame = ctk.CTkFrame(master, fg_color="transparent")
    eyebrow(frame, f"{code}  /  {title}", accent=True).pack(fill="x")
    ctk.CTkLabel(frame, text=title, font=t.large_title(), text_color=t.TEXT,
                 anchor="w").pack(fill="x")
    frame.subtitle = ctk.CTkLabel(frame, text=subtitle, font=t.body(),
                                  text_color=t.TEXT_SECONDARY, anchor="w", justify="left")
    frame.subtitle.pack(fill="x", pady=(t.XS, 0))
    return frame


# --- containers -----------------------------------------------------------------------
class Card(ctk.CTkFrame):
    """Panel with a hairline border, an optional code ('01') and title."""

    def __init__(self, master, title=None, subtitle=None, code=None, **kwargs):
        super().__init__(master, fg_color=t.CARD, corner_radius=t.RADIUS,
                         border_width=1, border_color=t.BORDER, **kwargs)
        self.grid_columnconfigure(0, weight=1)
        row = 0
        if title:
            head = ctk.CTkFrame(self, fg_color="transparent")
            head.grid(row=0, column=0, sticky="ew", padx=t.M, pady=(t.M, 0))
            if code:
                ctk.CTkLabel(head, text=code, font=t.mono(12, bold=True),
                             text_color=t.ACCENT).pack(side="left", padx=(0, t.S))
            ctk.CTkLabel(head, text=title, font=t.headline(), text_color=t.TEXT,
                         anchor="w").pack(side="left")
            row = 1
        if subtitle:
            sub = ctk.CTkLabel(self, text=subtitle, font=t.caption(), text_color=t.TEXT_SECONDARY,
                               anchor="w", justify="left", wraplength=500)
            sub.grid(row=row, column=0, sticky="ew", padx=t.M)
            # Re-wrap the subtitle to the panel's width whenever it is resized.
            scaling = self._get_widget_scaling()
            self.bind("<Configure>", lambda e: sub.configure(
                wraplength=max(200, int(e.width / scaling) - 2 * t.M)), add="+")
            row += 1
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.grid(row=row, column=0, sticky="nsew", padx=t.M, pady=t.M)
        # Column 3 is a spacer, so label / input / unit (columns 0-2) stay together.
        self.body.grid_columnconfigure(3, weight=1)
        self.grid_rowconfigure(row, weight=1)


# --- controls -----------------------------------------------------------------------------
def primary_button(master, text, command, **kwargs):
    return ctk.CTkButton(master, text=text, command=command, height=t.CONTROL_HEIGHT,
                         corner_radius=t.CONTROL_RADIUS, fg_color=t.ACCENT,
                         hover_color=t.ACCENT_HOVER, text_color=t.ON_ACCENT,
                         font=t.font(13, bold=True), **kwargs)


def secondary_button(master, text, command, **kwargs):
    return ctk.CTkButton(master, text=text, command=command, height=t.CONTROL_HEIGHT,
                         corner_radius=t.CONTROL_RADIUS, fg_color="transparent",
                         border_width=1, border_color=t.FIELD_BORDER,
                         hover_color=t.FIELD, text_color=t.TEXT, font=t.font(13), **kwargs)


def entry(master, width=140, placeholder="", numeric=True):
    return ctk.CTkEntry(master, width=width, height=t.CONTROL_HEIGHT,
                        corner_radius=t.CONTROL_RADIUS, border_width=1,
                        border_color=t.FIELD_BORDER, fg_color=t.FIELD, text_color=t.TEXT,
                        placeholder_text=placeholder,
                        font=t.mono(13) if numeric else t.body())


def option_menu(master, values, command=None, width=200):
    return ctk.CTkOptionMenu(master, values=values, command=command, width=width,
                             height=t.CONTROL_HEIGHT, corner_radius=t.CONTROL_RADIUS,
                             fg_color=t.FIELD, button_color=t.FIELD_BORDER,
                             button_hover_color=t.ACCENT, text_color=t.TEXT,
                             dropdown_fg_color=t.CARD, dropdown_text_color=t.TEXT,
                             dropdown_hover_color=t.SELECTED_ROW,
                             font=t.body(), dropdown_font=t.body(), dynamic_resizing=False)


def segmented(master, values, command=None, width=None):
    """Segmented control; by default each segment gets about 110 px."""
    return ctk.CTkSegmentedButton(master, values=values, command=command,
                                  width=width or 110 * len(values),
                                  height=t.CONTROL_HEIGHT, corner_radius=t.CONTROL_RADIUS,
                                  fg_color=t.FIELD_BORDER, selected_color=t.SELECTED_ROW,
                                  selected_hover_color=t.SELECTED_ROW, unselected_color=t.FIELD,
                                  unselected_hover_color=t.BORDER, text_color=t.TEXT,
                                  font=t.font(13))


def set_entry(widget, value):
    widget.delete(0, "end")
    if value is not None:
        widget.insert(0, f"{value:g}" if isinstance(value, float) else str(value))


class FormRow:
    """A label, an input and a unit, laid out in one grid row."""

    def __init__(self, master, row, text, unit="", width=140, widget=None, numeric=True):
        label(master, text).grid(row=row, column=0, sticky="w", pady=t.XS, padx=(0, t.M))
        self.widget = widget or entry(master, width=width, numeric=numeric)
        self.widget.grid(row=row, column=1, sticky="w", pady=t.XS)
        if unit:
            ctk.CTkLabel(master, text=unit, font=t.mono(12), text_color=t.TEXT_SECONDARY,
                         anchor="w").grid(row=row, column=2, sticky="w", padx=(t.S, 0))

    def get(self):
        return self.widget.get()

    def set(self, value):
        set_entry(self.widget, value)


class StatusLabel(ctk.CTkLabel):
    """Inline message: shows errors and confirmations under a form."""

    COLORS = {"error": t.ERROR, "warning": t.WARNING, "success": t.SUCCESS, "info": t.TEXT_SECONDARY}
    ICONS = {"error": "⚠  ", "warning": "⚠  ", "success": "✓  ", "info": ""}

    def __init__(self, master, **kwargs):
        super().__init__(master, text="", font=t.caption(), anchor="w", justify="left",
                         wraplength=440, **kwargs)

    def show(self, text, kind="info"):
        self.configure(text=self.ICONS[kind] + text if text else "",
                       text_color=self.COLORS[kind])

    def clear(self):
        self.configure(text="")


# --- engineering displays ------------------------------------------------------------------
class FormulaPlate(ctk.CTkFrame):
    """The governing equation and a legend of its symbols, as in a handbook."""

    def __init__(self, master, formula, legend, note=""):
        super().__init__(master, fg_color=t.FIELD, corner_radius=t.CONTROL_RADIUS,
                         border_width=1, border_color=t.FIELD_BORDER)
        eyebrow(self, "Governing equation", accent=True).pack(fill="x", padx=t.M, pady=(t.S, 0))
        ctk.CTkLabel(self, text=formula, font=t.mono(19, bold=True), text_color=t.TEXT,
                     anchor="w").pack(fill="x", padx=t.M, pady=(t.XS, t.S))
        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="x", padx=t.M, pady=(0, t.S))
        for i, (symbol, meaning, unit) in enumerate(legend):
            ctk.CTkLabel(grid, text=symbol, font=t.mono(12, bold=True), text_color=t.ACCENT,
                         anchor="w", width=40).grid(row=i, column=0, sticky="w")
            ctk.CTkLabel(grid, text=meaning, font=t.caption(), text_color=t.TEXT,
                         anchor="w").grid(row=i, column=1, sticky="w")
            ctk.CTkLabel(grid, text=unit, font=t.mono(11), text_color=t.TEXT_SECONDARY,
                         anchor="w").grid(row=i, column=2, sticky="w", padx=(t.M, 0))
        if note:
            ctk.CTkLabel(self, text=note, font=t.caption(), text_color=t.TEXT_SECONDARY,
                         anchor="w", justify="left", wraplength=380).pack(
                fill="x", padx=t.M, pady=(0, t.S))


class Readout(ctk.CTkFrame):
    """Instrument-style numeric display: caption, large value, unit."""

    def __init__(self, master, caption="", value="—", unit=""):
        super().__init__(master, fg_color="transparent")
        self.caption = eyebrow(self, caption)
        self.caption.pack(fill="x")
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x")
        self.value = ctk.CTkLabel(row, text=value, font=t.mono(32, bold=True),
                                  text_color=t.TEXT, anchor="w")
        self.value.pack(side="left")
        self.unit = ctk.CTkLabel(row, text=unit, font=t.mono(15), text_color=t.TEXT_SECONDARY,
                                 anchor="sw")
        self.unit.pack(side="left", padx=(t.S, 0), pady=(0, 6))

    def set(self, caption=None, value=None, unit=None):
        if caption is not None:
            self.caption.configure(text=caption.upper())
        if value is not None:
            self.value.configure(text=value)
        if unit is not None:
            self.unit.configure(text=unit)


class CoatingTile(ctk.CTkFrame):
    """
    A coating shown like a periodic-table cell: index, category code, chemical
    symbol, name, density and hardness, with a category colour band.
    """

    def __init__(self, master, coating, index, command=None, width=150, height=150, big=False):
        super().__init__(master, width=width, height=height, fg_color=t.CARD,
                         corner_radius=t.CONTROL_RADIUS, border_width=1,
                         border_color=t.BORDER)
        self.grid_propagate(False)
        self.pack_propagate(False)
        self.coating = coating
        self._command = command
        color = t.CATEGORY[coating.category]
        self.band = ctk.CTkFrame(self, height=5, corner_radius=0, fg_color=color)
        self.band.pack(fill="x", padx=1, pady=(1, 0))

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=t.S, pady=(t.XS, 0))
        self.index_label = ctk.CTkLabel(top, text=f"{index:02d}", font=t.mono(11),
                                        text_color=t.TEXT_SECONDARY)
        self.index_label.pack(side="left")
        ctk.CTkLabel(top, text=t.CATEGORY_CODE[coating.category], font=t.eyebrow(),
                     text_color=color).pack(side="right")

        self.symbol = ctk.CTkLabel(self, text=t.SYMBOLS.get(coating.name, coating.name),
                                   font=t.font(40 if big else 26, bold=True), text_color=t.TEXT)
        self.symbol.pack(pady=(0 if big else 2, 0))
        self.name_label = ctk.CTkLabel(self, text=coating.name, font=t.caption(),
                                       text_color=t.TEXT_SECONDARY)
        self.name_label.pack()
        hardness = f"{coating.hardness.value:g}" if coating.hardness else "—"
        self.data = ctk.CTkLabel(self, text=f"ρ {coating.density.value:g}   HV {hardness}",
                                 font=t.mono(11), text_color=t.TEXT_SECONDARY)
        self.data.pack(side="bottom", pady=(0, t.S))

        if command:
            for widget in self._all_widgets():
                widget.bind("<Button-1>", lambda _e: self._command(self.coating))
                widget.bind("<Enter>", lambda _e: self._hover(True))
                widget.bind("<Leave>", lambda _e: self._hover(False))
                widget.configure(cursor="hand2")
        self._selected = False
        self._enabled = True

    def _all_widgets(self):
        stack, found = [self], []
        while stack:
            w = stack.pop()
            found.append(w)
            stack.extend(w.winfo_children())
        return found

    def _hover(self, inside):
        if not self._selected and self._enabled:
            self.configure(border_color=t.ACCENT if inside else t.BORDER)

    def set_state(self, selected=False, enabled=True):
        """Selected tiles get an accent border; unsuitable ones are dimmed."""
        self._selected, self._enabled = selected, enabled
        self.configure(border_color=t.ACCENT if selected else t.BORDER,
                       border_width=2 if selected else 1)
        self.symbol.configure(text_color=t.TEXT if enabled else t.BORDER)
        self.band.configure(fg_color=t.CATEGORY[self.coating.category] if enabled else t.BORDER)


def category_legend(master):
    """Inline legend: coloured squares for metallic, alloy and ceramic."""
    frame = ctk.CTkFrame(master, fg_color="transparent")
    for name, color in t.CATEGORY.items():
        ctk.CTkFrame(frame, width=10, height=10, corner_radius=2, fg_color=color).pack(
            side="left", padx=(t.M, t.XS))
        ctk.CTkLabel(frame, text=name, font=t.caption(), text_color=t.TEXT_SECONDARY).pack(side="left")
    return frame


# --- tables --------------------------------------------------------------------------------
class Table(ctk.CTkFrame):
    """A ttk.Treeview styled like a datasheet: striped rows, condensed headers."""

    def __init__(self, master, columns, widths=None, height=8):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=height,
                                 style="Data.Treeview", selectmode="browse")
        widths = widths or {}
        for col in columns:
            self.tree.heading(col, text=col.upper(), anchor="w")
            self.tree.column(col, width=widths.get(col, 100), anchor="w", stretch=True)
        self.tree.grid(row=0, column=0, sticky="nsew")
        bar = ctk.CTkScrollbar(self, command=self.tree.yview, width=10)
        bar.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=bar.set)
        self.restyle()

    def restyle(self):
        self.tree.tag_configure("odd", background=t.pick(t.STRIPE))
        self.tree.tag_configure("even", background=t.pick(t.CARD))

    def set_rows(self, rows):
        self.restyle()
        self.tree.delete(*self.tree.get_children())
        for i, row in enumerate(rows):
            self.tree.insert("", "end", values=["" if v is None else v for v in row],
                             tags=("odd" if i % 2 else "even",))

    def selected(self):
        selection = self.tree.selection()
        return self.tree.item(selection[0], "values") if selection else None


# --- charts --------------------------------------------------------------------------------
class ChartView(ctk.CTkFrame):
    """
    Holds one embedded Matplotlib figure and swaps it on redraw.

    Hovering a bar or point shows its exact value: charts attach a list of
    (artist, text) pairs as ``figure.hover_targets``.
    """

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._figure_canvas = None
        self._tip = None

    def show(self, figure):
        if self._figure_canvas is not None:
            self._figure_canvas.get_tk_widget().destroy()
        self.figure = figure
        self._figure_canvas = FigureCanvasTkAgg(figure, master=self)
        self._figure_canvas.draw()
        widget = self._figure_canvas.get_tk_widget()
        widget.configure(highlightthickness=0, bd=0)
        widget.pack(fill="both", expand=True)
        self._tip = None
        if getattr(figure, "hover_targets", None):
            self._figure_canvas.mpl_connect("motion_notify_event", self._on_move)

    def _on_move(self, event):
        hit = None
        if event.inaxes is not None:
            for artist, text in self.figure.hover_targets:
                if artist.axes is event.inaxes and artist.contains(event)[0]:
                    hit = text
                    break
        ax = event.inaxes
        if hit is None:
            if self._tip is not None and self._tip.get_visible():
                self._tip.set_visible(False)
                self._figure_canvas.draw_idle()
            return
        if self._tip is None or self._tip.axes is not ax:
            colors = getattr(self.figure, "tip_colors", ("#14171A", "#FFFFFF"))
            self._tip = ax.annotate("", (0, 0), xytext=(12, 12), textcoords="offset points",
                                    fontsize=9, color=colors[1],
                                    bbox=dict(boxstyle="round,pad=0.4", fc=colors[0], ec="none"),
                                    zorder=10)
        self._tip.xy = (event.xdata, event.ydata)
        self._tip.set_text(hit)
        self._tip.set_visible(True)
        self._figure_canvas.draw_idle()


def fmt(value, digits=4):
    """Compact number formatting for tables."""
    if value is None or (isinstance(value, float) and value != value):
        return "—"
    if isinstance(value, (int, float)):
        if value == 0:
            return "0"
        if abs(value) >= 1e5 or abs(value) < 1e-3:
            return f"{value:.{digits - 1}e}"
        return f"{value:,.{digits}g}" if abs(value) < 1000 else f"{value:,.0f}"
    return str(value)
