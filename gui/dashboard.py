"""
Main window: sidebar navigation, shared application state and the
Dashboard (overview) page.

The ``App`` object holds everything the pages share: the database, the
loaded materials, the current selection and the last calculation results.
Pages call ``app.notify()`` after changing shared state, and every page's
``refresh()`` method updates itself.
"""

import customtkinter as ctk

from core.material import PUBLISHED
from database.database import Database
from database.seed_data import ENVIRONMENTS
from gui import theme as t
from gui.widgets import Card, label, page_header, primary_button, secondary_button


class App(ctk.CTk):
    def __init__(self, db_path=None):
        super().__init__()
        self.title("SurfaceCoat Pro")
        self.geometry("1280x820")
        self.minsize(1100, 700)
        self.configure(fg_color=t.WINDOW)

        # --- shared state -------------------------------------------------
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

        # Imported here to avoid circular imports (pages import nothing from App).
        from gui.analysis_page import AnalysisPage
        from gui.material_page import MaterialPage
        from gui.results_page import ResultsPage

        self.pages = {}
        for name, cls in (("Dashboard", DashboardPage), ("Materials", MaterialPage),
                          ("Analysis", AnalysisPage), ("Results", ResultsPage)):
            self.pages[name] = cls(self, self)
        self.show("Dashboard")

    # --- state helpers ----------------------------------------------------
    def current_coating(self):
        return next(c for c in self.coatings if c.name == self.selection["coating"])

    def current_substrate(self):
        return next(s for s in self.substrates if s.name == self.selection["substrate"])

    def suitable_coatings(self):
        """Coatings listed for the selected substrate and environment."""
        return [c for c in self.coatings
                if c.is_suitable_for(self.selection["substrate"], self.selection["environment"])]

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

    # --- layout -----------------------------------------------------------
    def _build_sidebar(self):
        bar = ctk.CTkFrame(self, width=t.SIDEBAR_WIDTH, corner_radius=0, fg_color=t.SIDEBAR)
        bar.grid(row=0, column=0, sticky="nsw")
        bar.grid_propagate(False)
        bar.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(bar, text="SurfaceCoat Pro", font=t.font(18, "bold", display=True),
                     text_color=t.TEXT, anchor="w").grid(row=0, column=0, sticky="ew",
                                                          padx=t.M, pady=(t.L, 0))
        ctk.CTkLabel(bar, text="Coating selection & optimization", font=t.caption(),
                     text_color=t.TEXT_SECONDARY, anchor="w").grid(
            row=1, column=0, sticky="ew", padx=t.M, pady=(0, t.L))

        self._nav = {}
        items = (("Dashboard", "⌂  Dashboard"), ("Materials", "▦  Materials"),
                 ("Analysis", "∑  Analysis"), ("Results", "★  Results & Report"))
        for i, (name, text) in enumerate(items, start=2):
            button = ctk.CTkButton(bar, text=text, anchor="w", height=34,
                                   corner_radius=t.CONTROL_RADIUS, font=t.body(),
                                   fg_color="transparent", hover_color=t.SEPARATOR,
                                   text_color=t.TEXT, command=lambda n=name: self.show(n))
            button.grid(row=i, column=0, sticky="ew", padx=t.S, pady=1)
            self._nav[name] = button

        bar.grid_rowconfigure(10, weight=1)
        ctk.CTkLabel(bar, text="Appearance", font=t.caption(), text_color=t.TEXT_SECONDARY,
                     anchor="w").grid(row=11, column=0, sticky="ew", padx=t.M)
        mode = ctk.CTkSegmentedButton(
            bar, values=["Light", "Dark", "System"], command=self._set_mode,
            height=28, corner_radius=t.CONTROL_RADIUS, font=t.caption(),
            fg_color=t.FIELD, selected_color=t.CARD, selected_hover_color=t.CARD,
            unselected_color=t.FIELD, unselected_hover_color=t.SEPARATOR, text_color=t.TEXT)
        mode.set("System")
        mode.grid(row=12, column=0, sticky="ew", padx=t.M, pady=(t.XS, t.M))

    def show(self, name):
        # Only the active page is placed in the window; the others are hidden.
        self.current = name
        for key, page in self.pages.items():
            if key == name:
                page.grid(row=0, column=1, sticky="nsew")
            else:
                page.grid_remove()
        for key, button in self._nav.items():
            active = key == name
            button.configure(fg_color=t.ACCENT if active else "transparent",
                             text_color="#FFFFFF" if active else t.TEXT,
                             hover_color=t.ACCENT_HOVER if active else t.SEPARATOR)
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
                         scrollbar_button_color=t.SEPARATOR)
        self.app = app
        self.grid_columnconfigure(0, weight=1)

    def refresh(self):
        """Update the page from the shared state (override in subclasses)."""

    def on_theme_change(self):
        """Redraw anything that is not a CustomTkinter widget (charts)."""
        self.refresh()


class DashboardPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app)
        page_header(self, "Dashboard",
                    "Select a coating for steel or aluminum, analyze thickness, corrosion, "
                    "wear and cost,\nthen rank the options and export a PDF report.").grid(
            row=0, column=0, sticky="ew", padx=t.XL, pady=(t.XL, t.L))

        # Stat tiles
        tiles = ctk.CTkFrame(self, fg_color="transparent")
        tiles.grid(row=1, column=0, sticky="ew", padx=t.XL)
        self._tiles = {}
        for i, key in enumerate(("Coatings", "Categories", "Published values", "My measurements")):
            tiles.grid_columnconfigure(i, weight=1, uniform="tile")
            card = ctk.CTkFrame(tiles, fg_color=t.CARD, corner_radius=t.RADIUS)
            card.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else t.S, 0))
            value = ctk.CTkLabel(card, text="-", font=t.font(30, "bold", display=True),
                                 text_color=t.TEXT, anchor="w")
            value.pack(fill="x", padx=t.M, pady=(t.M, 0))
            label(card, key, secondary=True, font=t.caption()).pack(fill="x", padx=t.M,
                                                                    pady=(0, t.M))
            self._tiles[key] = value

        # Current selection
        self.selection_card = Card(self, "Current selection",
                                   "Used by the analysis, optimization and report.")
        self.selection_card.grid(row=2, column=0, sticky="ew", padx=t.XL, pady=(t.M, 0))
        body = self.selection_card.body
        self._selection_labels = {}
        for i, key in enumerate(("Substrate", "Coating", "Environment", "Application")):
            body.grid_columnconfigure(i, weight=1, uniform="sel")
            label(body, key, secondary=True, font=t.caption()).grid(row=0, column=i, sticky="w")
            value = label(body, "-", font=t.headline())
            value.grid(row=1, column=i, sticky="w")
            self._selection_labels[key] = value
        secondary_button(body, "Change selection", lambda: app.show("Materials"),
                         width=160).grid(row=2, column=0, sticky="w", pady=(t.M, 0))

        # Workflow steps
        steps = ctk.CTkFrame(self, fg_color="transparent")
        steps.grid(row=3, column=0, sticky="ew", padx=t.XL, pady=(t.M, t.XL))
        workflow = (
            ("1  Select", "Choose substrate, coating, environment and application. "
                          "Browse the material database and its data sources.", "Materials"),
            ("2  Analyze", "Thickness check, corrosion rate (weight loss), wear volume "
                           "(Archard) and coating cost.", "Analysis"),
            ("3  Optimize & report", "Weight corrosion, wear and cost, rank the coatings, "
                                     "compare charts and export a PDF report.", "Results"),
        )
        for i, (heading, text, page) in enumerate(workflow):
            steps.grid_columnconfigure(i, weight=1, uniform="step")
            card = Card(steps, heading)
            card.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else t.S, 0))
            label(card.body, text, secondary=True, wraplength=280).grid(
                row=0, column=0, columnspan=3, sticky="w")
            primary_button(card.body, "Open", lambda p=page: app.show(p), width=100).grid(
                row=1, column=0, sticky="w", pady=(t.M, 0))

        # Data note
        note = label(self, "Values are labelled published, illustrative, estimated or "
                           "experimental. Illustrative values are for demonstration only.",
                     secondary=True, font=t.caption())
        note.grid(row=4, column=0, sticky="w", padx=t.XL, pady=(0, t.XL))

    def refresh(self):
        coatings = self.app.coatings
        published = sum(
            1 for c in coatings
            for prop in (c.density, c.hardness, c.wear_coefficient)
            if prop is not None and prop.data_type == PUBLISHED)
        published += sum(1 for c in coatings for env in ENVIRONMENTS
                         if (r := c.corrosion_rate(env)) and r.data_type == PUBLISHED)
        self._tiles["Coatings"].configure(text=str(len(coatings)))
        self._tiles["Categories"].configure(text=str(len({c.category for c in coatings})))
        self._tiles["Published values"].configure(text=str(published))
        self._tiles["My measurements"].configure(text=str(len(self.app.db.measurements_dataframe())))
        sel = self.app.selection
        for key in self._selection_labels:
            self._selection_labels[key].configure(text=sel[key.lower()])
