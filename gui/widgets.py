"""
Reusable widgets so every page looks the same: cards, form rows, tables,
embedded charts and inline status messages.
"""

from tkinter import ttk

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from gui import theme as t


class Card(ctk.CTkFrame):
    """White rounded panel with an optional headline."""

    def __init__(self, master, title=None, subtitle=None, **kwargs):
        super().__init__(master, fg_color=t.CARD, corner_radius=t.RADIUS, **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self._row = 0
        if title:
            ctk.CTkLabel(self, text=title, font=t.headline(), text_color=t.TEXT,
                         anchor="w").grid(row=0, column=0, sticky="ew",
                                          padx=t.M, pady=(t.M, 0))
            self._row = 1
        if subtitle:
            ctk.CTkLabel(self, text=subtitle, font=t.caption(), text_color=t.TEXT_SECONDARY,
                         anchor="w", justify="left").grid(row=self._row, column=0,
                                                          sticky="ew", padx=t.M)
            self._row += 1
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.grid(row=self._row, column=0, sticky="nsew", padx=t.M, pady=t.M)
        # Column 3 is a spacer, so label / input / unit (columns 0-2) stay together.
        self.body.grid_columnconfigure(3, weight=1)
        self.grid_rowconfigure(self._row, weight=1)


def page_header(master, title, subtitle):
    frame = ctk.CTkFrame(master, fg_color="transparent")
    ctk.CTkLabel(frame, text=title, font=t.large_title(), text_color=t.TEXT,
                 anchor="w").pack(fill="x")
    ctk.CTkLabel(frame, text=subtitle, font=t.body(), text_color=t.TEXT_SECONDARY,
                 anchor="w", justify="left").pack(fill="x", pady=(t.XS, 0))
    return frame


def label(master, text, secondary=False, font=None, **kwargs):
    return ctk.CTkLabel(master, text=text, font=font or t.body(),
                        text_color=t.TEXT_SECONDARY if secondary else t.TEXT,
                        anchor="w", justify="left", **kwargs)


def primary_button(master, text, command, **kwargs):
    return ctk.CTkButton(master, text=text, command=command, height=t.CONTROL_HEIGHT,
                         corner_radius=t.CONTROL_RADIUS, fg_color=t.ACCENT,
                         hover_color=t.ACCENT_HOVER, text_color="#FFFFFF",
                         font=t.font(13, "bold"), **kwargs)


def secondary_button(master, text, command, **kwargs):
    return ctk.CTkButton(master, text=text, command=command, height=t.CONTROL_HEIGHT,
                         corner_radius=t.CONTROL_RADIUS, fg_color=t.FIELD,
                         hover_color=t.SEPARATOR, text_color=t.ACCENT,
                         font=t.font(13), **kwargs)


def entry(master, width=140, placeholder=""):
    return ctk.CTkEntry(master, width=width, height=t.CONTROL_HEIGHT,
                        corner_radius=t.CONTROL_RADIUS, border_width=0,
                        fg_color=t.FIELD, text_color=t.TEXT,
                        placeholder_text=placeholder, font=t.body())


def option_menu(master, values, command=None, width=200):
    return ctk.CTkOptionMenu(master, values=values, command=command, width=width,
                             height=t.CONTROL_HEIGHT, corner_radius=t.CONTROL_RADIUS,
                             fg_color=t.FIELD, button_color=t.FIELD,
                             button_hover_color=t.SEPARATOR, text_color=t.TEXT,
                             dropdown_fg_color=t.CARD, dropdown_text_color=t.TEXT,
                             dropdown_hover_color=t.SELECTED_ROW,
                             font=t.body(), dropdown_font=t.body(), dynamic_resizing=False)


def segmented(master, values, command=None):
    return ctk.CTkSegmentedButton(master, values=values, command=command,
                                  height=t.CONTROL_HEIGHT, corner_radius=t.CONTROL_RADIUS,
                                  fg_color=t.FIELD, selected_color=t.CARD,
                                  selected_hover_color=t.CARD, unselected_color=t.FIELD,
                                  unselected_hover_color=t.SEPARATOR, text_color=t.TEXT,
                                  font=t.body())


def set_entry(widget, value):
    widget.delete(0, "end")
    if value is not None:
        widget.insert(0, f"{value:g}" if isinstance(value, float) else str(value))


class FormRow:
    """A label, an input and a unit, laid out in one grid row."""

    def __init__(self, master, row, text, unit="", width=140, widget=None):
        label(master, text).grid(row=row, column=0, sticky="w", pady=t.XS, padx=(0, t.M))
        self.widget = widget or entry(master, width=width)
        self.widget.grid(row=row, column=1, sticky="w", pady=t.XS)
        if unit:
            label(master, unit, secondary=True).grid(row=row, column=2, sticky="w",
                                                     padx=(t.S, 0))

    def get(self):
        return self.widget.get()

    def set(self, value):
        set_entry(self.widget, value)


class StatusLabel(ctk.CTkLabel):
    """Inline message: shows errors and confirmations under a form."""

    COLORS = {"error": t.ERROR, "warning": t.WARNING, "success": t.SUCCESS, "info": t.TEXT_SECONDARY}
    ICONS = {"error": "⚠ ", "warning": "⚠ ", "success": "✓ ", "info": ""}

    def __init__(self, master, **kwargs):
        super().__init__(master, text="", font=t.caption(), anchor="w", justify="left",
                         wraplength=420, **kwargs)

    def show(self, text, kind="info"):
        self.configure(text=self.ICONS[kind] + text if text else "",
                       text_color=self.COLORS[kind])

    def clear(self):
        self.configure(text="")


class Table(ctk.CTkFrame):
    """A ttk.Treeview styled like an Apple list, with a vertical scrollbar."""

    def __init__(self, master, columns, widths=None, height=8):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=height,
                                 style="Apple.Treeview", selectmode="browse")
        widths = widths or {}
        for col in columns:
            self.tree.heading(col, text=col, anchor="w")
            self.tree.column(col, width=widths.get(col, 100), anchor="w", stretch=True)
        self.tree.grid(row=0, column=0, sticky="nsew")
        bar = ctk.CTkScrollbar(self, command=self.tree.yview, width=10)
        bar.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=bar.set)

    def set_rows(self, rows):
        self.tree.delete(*self.tree.get_children())
        for row in rows:
            self.tree.insert("", "end", values=["" if v is None else v for v in row])

    def selected(self):
        selection = self.tree.selection()
        return self.tree.item(selection[0], "values") if selection else None


class ChartView(ctk.CTkFrame):
    """Holds one embedded Matplotlib figure and swaps it on redraw."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._figure_canvas = None

    def show(self, figure):
        if self._figure_canvas is not None:
            self._figure_canvas.get_tk_widget().destroy()
        self._figure_canvas = FigureCanvasTkAgg(figure, master=self)
        self._figure_canvas.draw()
        widget = self._figure_canvas.get_tk_widget()
        widget.configure(highlightthickness=0, bd=0)
        widget.pack(fill="both", expand=True)


def fmt(value, digits=4):
    """Compact number formatting for tables."""
    if value is None or (isinstance(value, float) and value != value):
        return "-"
    if isinstance(value, (int, float)):
        if value == 0:
            return "0"
        if abs(value) >= 1e5 or abs(value) < 1e-3:
            return f"{value:.{digits - 1}e}"
        return f"{value:,.{digits}g}" if abs(value) < 1000 else f"{value:,.0f}"
    return str(value)
