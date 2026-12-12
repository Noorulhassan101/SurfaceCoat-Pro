"""
Main window: sidebar navigation, shared application state, error handling
and the Dashboard page.

The ``App`` object holds everything the pages share: the database, the
loaded materials, the current selection and the last calculation results.
Pages call ``app.notify()`` after changing shared state; the visible page's
``refresh()`` method then updates it (hidden pages refresh when shown).
"""

import logging
import math
import tkinter as tk
import traceback
from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk
from PIL import ImageTk

from core.material import ILLUSTRATIVE, PUBLISHED
from database.database import Database, default_db_path
from database.seed_data import ENVIRONMENTS
from gui import graphics
from gui import theme as t
from gui.widgets import (Card, CoatingTile, Readout, category_legend, eyebrow, label,
                         primary_button, secondary_button)

NAV = (("Dashboard", "00", "Dashboard"), ("Materials", "01", "Materials"),
       ("Analysis", "02", "Analysis"), ("Results", "03", "Results & Report"))

log = logging.getLogger("surfacecoat")


class App(ctk.CTk):
    def __init__(self, db_path=None):
        super().__init__()
        self.title("SurfaceCoat Pro — Coating Materials Engineering")
        self.geometry("1320x860")
        self.minsize(1140, 720)
        self.configure(fg_color=t.WINDOW)
        self._setup_logging(db_path)

        # --- shared state ---------------------------------------------------
        self.db = Database(db_path)
        self.substrates = self.db.load_substrates()
        self.coatings = self.db.load_coatings()
        self.selection = {"substrate": "Steel", "coating": "Zinc",
                          "environment": "Atmospheric", "application": "General Protection"}
        self.analyses = {}   # "thickness" | "corrosion" | "wear" | "cost" -> Analyzer
        self.engine = None   # last OptimizationEngine run
        self.current = None  # name of the visible page
        self._theme_dirty = set()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        t.style_tables(self)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_sidebar()

        from gui.analysis_page import AnalysisPage
        from gui.material_page import MaterialPage
        from gui.results_page import ResultsPage

        self.pages = {}
        for name, cls in (("Dashboard", DashboardPage), ("Materials", MaterialPage),
                          ("Analysis", AnalysisPage), ("Results", ResultsPage)):
            self.pages[name] = cls(self, self)
        self.show("Dashboard")

    # --- error handling -----------------------------------------------------
    def _setup_logging(self, db_path):
        folder = Path(db_path).parent if db_path else Path(default_db_path()).parent
        self.log_path = folder / "surfacecoat.log"
        # delay=True: the log file is only created when something is written to it.
        handler = logging.FileHandler(self.log_path, delay=True, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        log.addHandler(handler)
        log.setLevel(logging.INFO)

    def report_callback_exception(self, exc, value, tb):
        """Any unexpected error in a button or callback: log it, tell the user, keep running."""
        log.error("Unexpected error\n%s", "".join(traceback.format_exception(exc, value, tb)))
        messagebox.showerror(
            "SurfaceCoat Pro",
            f"Something went wrong: {value}\n\nThe application is still running. "
            f"Details were saved to:\n{self.log_path}")

    # --- state helpers ------------------------------------------------------
    def current_coating(self):
        return next(c for c in self.coatings if c.name == self.selection["coating"])

    def current_substrate(self):
        return next(s for s in self.substrates if s.name == self.selection["substrate"])

    def suitable_coatings(self):
        """Coatings listed for the selected substrate and environment."""
        return [c for c in self.coatings
                if c.is_suitable_for(self.selection["substrate"], self.selection["environment"])]

    def display_thickness(self, coating):
        """Thickness for drawings: the analysed value, else a typical one."""
        analyzer = self.analyses.get("thickness")
        if analyzer and analyzer.result and analyzer.coating.name == coating.name:
            return analyzer.result["thickness_um"], analyzer.result["range_status"]
        if coating.thickness_ranges:
            r = coating.thickness_ranges[0]
            return float(f"{math.sqrt(r.min_um * r.max_um):.2g}"), "ok"
        return 25.0, "no_data"

    def select(self, **changes):
        """Change the selection; keep the coating valid for the new filters."""
        self.selection.update(changes)
        names = [c.name for c in self.suitable_coatings()]
        if names and self.selection["coating"] not in names:
            self.selection["coating"] = names[0]
        self.notify()

    def reload_materials(self):
        """Re-read coatings after the user edits prices or adds measurements."""
        self.coatings = self.db.load_coatings()
        self.notify()

    def notify(self):
        """Refresh the visible page; the others refresh when they are shown."""
        self.pages[self.current].refresh()

    # --- sidebar ------------------------------------------------------------
    def _build_sidebar(self):
        bar = ctk.CTkFrame(self, width=t.SIDEBAR_WIDTH, corner_radius=0, fg_color=t.SIDEBAR)
        bar.grid(row=0, column=0, sticky="nsw")
        bar.grid_propagate(False)
        bar.grid_columnconfigure(0, weight=1)

        brand = ctk.CTkFrame(bar, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="ew", padx=t.M, pady=(t.L, t.L))
        mark = ctk.CTkImage(graphics.logo(112), size=(40, 40))
        ctk.CTkLabel(brand, image=mark, text="").pack(side="left")
        names = ctk.CTkFrame(brand, fg_color="transparent")
        names.pack(side="left", padx=(t.S + 2, 0))
        ctk.CTkLabel(names, text="SurfaceCoat Pro", font=t.font(17, bold=True),
                     text_color="#F2F4F6", anchor="w").pack(fill="x")
        ctk.CTkLabel(names, text="COATING MATERIALS ENGINEERING", font=t.eyebrow(),
                     text_color=t.SIDEBAR_MUTED, anchor="w").pack(fill="x")

        ctk.CTkLabel(bar, text="WORKFLOW", font=t.eyebrow(), text_color=t.SIDEBAR_MUTED,
                     anchor="w").grid(row=1, column=0, sticky="ew", padx=t.M + 4, pady=(0, t.XS))
        self._nav = {}
        for i, (name, code, text) in enumerate(NAV, start=2):
            item = ctk.CTkFrame(bar, fg_color="transparent", corner_radius=t.CONTROL_RADIUS, height=40)
            item.grid(row=i, column=0, sticky="ew", padx=t.S, pady=1)
            item.grid_propagate(False)
            item.grid_columnconfigure(2, weight=1)
            indicator = ctk.CTkFrame(item, width=3, height=22, corner_radius=2, fg_color="transparent")
            indicator.grid(row=0, column=0, padx=(2, t.S), pady=9)
            code_label = ctk.CTkLabel(item, text=code, font=t.mono(12), text_color=t.SIDEBAR_MUTED)
            code_label.grid(row=0, column=1, padx=(0, t.S))
            text_label = ctk.CTkLabel(item, text=text, font=t.font(14), text_color=t.SIDEBAR_TEXT,
                                      anchor="w")
            text_label.grid(row=0, column=2, sticky="ew")
            for widget in (item, indicator, code_label, text_label):
                widget.bind("<Button-1>", lambda _e, n=name: self.show(n))
                widget.bind("<Enter>", lambda _e, n=name: self._nav_hover(n, True))
                widget.bind("<Leave>", lambda _e, n=name: self._nav_hover(n, False))
                widget.configure(cursor="hand2")
            self._nav[name] = (item, indicator, code_label, text_label)

        bar.grid_rowconfigure(10, weight=1)
        ctk.CTkLabel(bar, text="APPEARANCE", font=t.eyebrow(), text_color=t.SIDEBAR_MUTED,
                     anchor="w").grid(row=11, column=0, sticky="ew", padx=t.M + 4)
        mode = ctk.CTkSegmentedButton(
            bar, values=["Light", "Dark", "System"], command=self._set_mode, height=28,
            corner_radius=t.CONTROL_RADIUS, font=t.caption(), fg_color="#2A2F36",
            selected_color="#3D444D", selected_hover_color="#3D444D",
            unselected_color="#22262C", unselected_hover_color="#2E333A", text_color="#E7E9EC")
        mode.set("System")
        mode.grid(row=12, column=0, sticky="ew", padx=t.M, pady=(t.XS, t.S))
        ctk.CTkLabel(bar, text="CSC-214 semester project\nMetallurgy & Materials Engineering",
                     font=t.caption(), text_color=t.SIDEBAR_MUTED, anchor="w", justify="left").grid(
            row=13, column=0, sticky="ew", padx=t.M + 4, pady=(0, t.M))

    def _nav_hover(self, name, inside):
        if name != self.current:
            self._nav[name][0].configure(fg_color=t.SIDEBAR_HOVER if inside else "transparent")

    def show(self, name):
        # Only the active page is placed in the window; the others are hidden.
        self.current = name
        for key, page in self.pages.items():
            if key == name:
                page.grid(row=0, column=1, sticky="nsew")
            else:
                page.grid_remove()
        for key, (item, indicator, code_label, text_label) in self._nav.items():
            active = key == name
            item.configure(fg_color=t.SIDEBAR_HOVER if active else "transparent")
            indicator.configure(fg_color=t.ACCENT if active else "transparent")
            code_label.configure(text_color=t.ACCENT if active else t.SIDEBAR_MUTED)
            text_label.configure(text_color="#FFFFFF" if active else t.SIDEBAR_TEXT,
                                 font=t.font(14, bold=active))
        self.pages[name].refresh()
        if name in self._theme_dirty:   # light/dark changed while the page was hidden
            self._theme_dirty.discard(name)
            self.pages[name].on_theme_change()

    def _set_mode(self, value):
        ctk.set_appearance_mode(value)
        t.style_tables(self)
        self.pages[self.current].on_theme_change()
        self._theme_dirty = {k for k in self.pages if k != self.current}

    def _on_close(self):
        self.db.close()
        self.quit()
        self.destroy()


class Page(ctk.CTkScrollableFrame):
    """Base class for pages: a scrollable area with standard margins."""

    def __init__(self, master, app):
        super().__init__(master, fg_color=t.WINDOW, corner_radius=0,
                         scrollbar_button_color=t.BORDER)
        self.app = app
        self.grid_columnconfigure(0, weight=1)

    def refresh(self):
        """Update the page from the shared state (override in subclasses)."""

    def on_theme_change(self):
        """Redraw anything that is not a CustomTkinter widget (charts, tables)."""
        self.refresh()


class Banner(tk.Canvas):
    """Edge-to-edge header image, cropped to the page width."""

    def __init__(self, master, height_logical, scaling):
        self._height = int(height_logical * scaling)
        super().__init__(master, height=self._height, highlightthickness=0, bd=0, bg="#101214")
        self._image = graphics.banner(2800, self._height, scale=scaling)
        self._photo = None
        self.bind("<Configure>", self._draw)

    def _draw(self, event):
        width = max(1, min(event.width, self._image.width))
        self._photo = ImageTk.PhotoImage(self._image.crop((0, 0, width, self._height)))
        self.delete("all")
        self.create_image(0, 0, image=self._photo, anchor="nw")


class CrossSectionView(ctk.CTkLabel):
    """
    Shows graphics.cross_section; light and dark images switch automatically.

    With ``size=None`` the drawing fills the width of its container and is
    redrawn (shortly after resizing stops) when the container changes size.
    """

    def __init__(self, master, size=(520, 300), aspect=0.58):
        super().__init__(master, text="")
        self._fixed = size
        self._size = size or (320, int(320 * aspect))
        self._aspect = aspect
        self._key = None
        self._args = None
        self._pending = None
        if size is None:
            master.bind("<Configure>", self._on_resize, add="+")

    def _on_resize(self, event):
        width = int(event.width / self._get_widget_scaling())
        if width > 50 and abs(width - self._size[0]) > 4:
            self._size = (width, int(width * self._aspect))
            if self._pending:
                self.after_cancel(self._pending)
            self._pending = self.after(150, self._redraw)

    def _redraw(self):
        self._pending = None
        if self._args:
            self._key = None
            self.update_view(*self._args)

    def update_view(self, coating, thickness_um, substrate, environment, status="ok"):
        self._args = (coating, thickness_um, substrate, environment, status)
        key = (coating.name, thickness_um, substrate.name, environment, status, self._size)
        if key == self._key:
            return
        self._key = key
        images = [graphics.cross_section(coating, thickness_um, substrate, environment, status,
                                         mode=m, size=self._size) for m in ("light", "dark")]
        self.configure(image=ctk.CTkImage(images[0], images[1], size=self._size))


class DashboardPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app)
        scaling = self._get_widget_scaling()
        Banner(self, 200, scaling).grid(row=0, column=0, sticky="ew")

        # --- coating library ---------------------------------------------------
        library = Card(self, "Coating library", code="A",
                       subtitle="Ten coatings in three families. Click a tile to select it; "
                                "dimmed tiles are not listed for the current substrate and environment.")
        library.grid(row=1, column=0, sticky="ew", padx=t.XL, pady=(t.L, 0))
        tiles = ctk.CTkFrame(library.body, fg_color="transparent")
        tiles.grid(row=0, column=0, columnspan=4, sticky="w")
        self.tiles = []
        for i, coating in enumerate(app.coatings):
            tile = CoatingTile(tiles, coating, i + 1, command=self._pick, width=158, height=150)
            tile.grid(row=i // 5, column=i % 5, padx=(0, t.S), pady=(0, t.S))
            self.tiles.append(tile)
        bottom = ctk.CTkFrame(library.body, fg_color="transparent")
        bottom.grid(row=1, column=0, columnspan=4, sticky="ew")
        category_legend(bottom).pack(side="left", padx=(0, t.L))
        self.pick_note = label(bottom, "", secondary=True, font=t.caption())
        self.pick_note.pack(side="left")

        # --- current system + figures ------------------------------------------
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.grid(row=2, column=0, sticky="ew", padx=t.XL, pady=(t.M, 0))
        row.grid_columnconfigure(0, weight=3)
        row.grid_columnconfigure(1, weight=2)

        system = Card(row, "Current coating system", code="B",
                      subtitle="Cross-section of the selected system at its typical (or analysed) thickness.")
        system.grid(row=0, column=0, sticky="nsew", padx=(0, t.S))
        holder = ctk.CTkFrame(system.body, fg_color="transparent", height=10)
        holder.grid(row=0, column=0, columnspan=4, sticky="ew")
        self.section = CrossSectionView(holder, size=None, aspect=0.5)   # fills the card width
        self.section.pack(anchor="w")
        facts = ctk.CTkFrame(system.body, fg_color="transparent")
        facts.grid(row=1, column=0, columnspan=4, sticky="ew", pady=(t.M, 0))
        self.facts = {}
        for i, key in enumerate(("Substrate", "Coating", "Environment", "Application")):
            facts.grid_columnconfigure(i, weight=1, uniform="facts")
            eyebrow(facts, key).grid(row=0, column=i, sticky="w")
            value = label(facts, "-", font=t.headline())
            value.grid(row=1, column=i, sticky="w")
            self.facts[key] = value
        secondary_button(system.body, "Change selection", lambda: app.show("Materials"),
                         width=170).grid(row=2, column=0, sticky="w", pady=(t.M, 0))

        figures = Card(row, "Database at a glance", code="C",
                       subtitle="Every value carries a unit, a data label and a source.")
        figures.grid(row=0, column=1, sticky="nsew")
        self.readouts = {}
        for i, key in enumerate(("Coatings", "Published values", "Illustrative values",
                                 "My measurements")):
            readout = Readout(figures.body, key)
            readout.grid(row=i, column=0, columnspan=4, sticky="w", pady=(0, t.M))
            self.readouts[key] = readout

        # --- process route ----------------------------------------------------------
        route = Card(self, "Process route", code="D",
                     subtitle="Work through the three stages; results carry into the PDF report.")
        route.grid(row=3, column=0, sticky="ew", padx=t.XL, pady=(t.M, t.XL))
        steps = (("01", "Select", "Substrate, coating, environment and application. "
                                  "Browse properties with their sources.", "Materials"),
                 ("02", "Analyze", "Thickness check, weight-loss corrosion rate, Archard wear "
                                   "volume and coating cost.", "Analysis"),
                 ("03", "Optimize & report", "Weight corrosion, wear and cost, rank the coatings "
                                             "and export the PDF report.", "Results"))
        for i, (code, heading, text, page) in enumerate(steps):
            route.body.grid_columnconfigure(i * 2, weight=1, uniform="step")
            step = ctk.CTkFrame(route.body, fg_color=t.FIELD, corner_radius=t.CONTROL_RADIUS,
                                border_width=1, border_color=t.FIELD_BORDER)
            step.grid(row=0, column=i * 2, sticky="nsew")
            ctk.CTkLabel(step, text=code, font=t.mono(22, bold=True), text_color=t.ACCENT,
                         anchor="w").pack(fill="x", padx=t.M, pady=(t.M, 0))
            ctk.CTkLabel(step, text=heading, font=t.headline(), text_color=t.TEXT,
                         anchor="w").pack(fill="x", padx=t.M)
            ctk.CTkLabel(step, text=text, font=t.caption(), text_color=t.TEXT_SECONDARY,
                         anchor="w", justify="left", wraplength=250).pack(fill="x", padx=t.M,
                                                                          pady=(t.XS, t.S))
            primary_button(step, "Open", lambda p=page: app.show(p), width=90).pack(
                anchor="w", padx=t.M, pady=(0, t.M))
            if i < len(steps) - 1:
                ctk.CTkLabel(route.body, text="→", font=t.font(24, bold=True),
                             text_color=t.ACCENT).grid(row=0, column=i * 2 + 1, padx=t.S)

    def _pick(self, coating):
        sel = self.app.selection
        if not coating.is_suitable_for(sel["substrate"], sel["environment"]):
            self.pick_note.configure(
                text=f"{coating.name} is not listed for {sel['substrate']} in a "
                     f"{sel['environment'].lower()} environment.")
            return
        self.pick_note.configure(text="")
        self.app.select(coating=coating.name)

    def refresh(self):
        app, sel = self.app, self.app.selection
        suitable = {c.name for c in app.suitable_coatings()}
        for tile in self.tiles:
            tile.set_state(selected=tile.coating.name == sel["coating"],
                           enabled=tile.coating.name in suitable)
        coating = app.current_coating()
        thickness, status = app.display_thickness(coating)
        self.section.update_view(coating, thickness, app.current_substrate(),
                                 sel["environment"], status)
        for key, widget in self.facts.items():
            widget.configure(text=sel[key.lower()])

        published = illustrative = 0
        for c in app.coatings:
            props = [c.density, c.hardness, c.wear_coefficient]
            props += [c.corrosion_rate(env) for env in ENVIRONMENTS]
            for p in props:
                if p is not None:
                    published += p.data_type == PUBLISHED
                    illustrative += p.data_type == ILLUSTRATIVE
        self.readouts["Coatings"].set(value=str(len(app.coatings)), unit="in 3 families")
        self.readouts["Published values"].set(value=str(published), unit="handbook / standard")
        self.readouts["Illustrative values"].set(value=str(illustrative), unit="demonstration only")
        self.readouts["My measurements"].set(value=str(len(app.db.measurements_dataframe())),
                                             unit="experimental")

