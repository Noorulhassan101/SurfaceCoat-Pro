"""
Results page: optimization settings, recommendation, ranking, comparison
charts and PDF report export.
"""

import os
from tkinter import filedialog

import customtkinter as ctk

from core.base import InputError
from core.optimization import (APPLICATION_WEIGHTS, CRITERIA, REFERENCE_DISTANCE_M,
                               REFERENCE_LOAD_N, OptimizationEngine)
from core.thickness import ThicknessAnalyzer
from gui import graphics
from gui import theme as t
from gui.dashboard import Page
from gui.widgets import (Card, ChartView, CoatingTile, FormRow, StatusLabel, Table, eyebrow,
                         fmt, label, page_header, primary_button, secondary_button, segmented)
from reports.report_generator import ReportGenerator
from visualization import charts

CHARTS = ("Scores", "Hardness", "Corrosion", "Wear", "Thickness vs cost")
CRITERION_LABELS = {"corrosion": "Corrosion resistance", "wear": "Wear resistance", "cost": "Cost"}


class ResultsPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app)
        self._weights_for = None
        self.header = page_header(self, "03", "Results & Report")
        self.header.grid(row=0, column=0, sticky="ew", padx=t.XL, pady=(t.XL, t.L))

        # --- settings ---------------------------------------------------------
        settings = Card(self, "Optimization settings", code="R1",
                        subtitle="Weights start from the Application choice; drag to change them. "
                                 "Cost is compared at the same area and thickness for every coating.")
        settings.grid(row=1, column=0, sticky="ew", padx=t.XL)
        b = settings.body
        b.grid_columnconfigure(3, weight=0)
        self.sliders, self.slider_values = {}, {}
        for i, name in enumerate(CRITERIA):
            b.grid_columnconfigure(i, weight=1, uniform="w")
            swatch = ctk.CTkFrame(b, fg_color="transparent")
            swatch.grid(row=0, column=i, sticky="w")
            ctk.CTkFrame(swatch, width=10, height=10, corner_radius=2,
                         fg_color=(t.CHART["light"]["criteria"][i], t.CHART["dark"]["criteria"][i])
                         ).pack(side="left", padx=(0, t.XS))
            eyebrow(swatch, CRITERION_LABELS[name]).pack(side="left")
            value = ctk.CTkLabel(b, text="", font=t.mono(22, bold=True), text_color=t.TEXT, anchor="w")
            value.grid(row=1, column=i, sticky="w")
            slider = ctk.CTkSlider(b, from_=0, to=100, number_of_steps=20, width=220,
                                   progress_color=t.ACCENT, button_color=t.ACCENT,
                                   button_hover_color=t.ACCENT_HOVER, fg_color=t.FIELD_BORDER,
                                   command=lambda _v, n=name: self._update_slider_label(n))
            slider.grid(row=2, column=i, sticky="w", pady=(t.XS, t.S))
            self.sliders[name], self.slider_values[name] = slider, value

        common = ctk.CTkFrame(b, fg_color="transparent")
        common.grid(row=3, column=0, columnspan=3, sticky="w", pady=(t.S, 0))
        self.area = FormRow(common, 0, "Surface area", "m²", width=100)
        self.thickness = FormRow(common, 1, "Thickness", "µm", width=100)
        self.area.set(1.0)
        self.thickness.set(25.0)
        self.include_illustrative = ctk.CTkSwitch(
            b, text="Include illustrative values (demonstration only)", font=t.body(),
            text_color=t.TEXT, progress_color=t.ACCENT)
        self.include_illustrative.select()
        self.include_illustrative.grid(row=4, column=0, columnspan=2, sticky="w", pady=(t.S, 0))

        buttons = ctk.CTkFrame(b, fg_color="transparent")
        buttons.grid(row=5, column=0, columnspan=3, sticky="w", pady=(t.M, 0))
        primary_button(buttons, "Rank coatings", self.run_ranking, width=140).pack(side="left")
        secondary_button(buttons, "Reset weights", self._reset_weights, width=130).pack(
            side="left", padx=(t.S, 0))
        self.settings_status = StatusLabel(b)
        self.settings_status.grid(row=6, column=0, columnspan=3, sticky="w", pady=(t.XS, 0))

        # --- recommendation ---------------------------------------------------
        best = Card(self, "Recommendation", code="R2")
        best.grid(row=2, column=0, sticky="ew", padx=t.XL, pady=(t.M, 0))
        best.body.grid_columnconfigure(1, weight=1)
        self.best_tile = ctk.CTkFrame(best.body, fg_color="transparent")
        self.best_tile.grid(row=0, column=0, rowspan=3, sticky="nw", padx=(0, t.L))
        self._tile_for = None
        eyebrow(best.body, "Best-ranked coating", accent=True).grid(row=0, column=1, sticky="w")
        self.best_name = label(best.body, "—", font=t.large_title())
        self.best_name.grid(row=1, column=1, sticky="w")
        self.best_text = label(best.body, "", wraplength=760)
        self.best_text.grid(row=2, column=1, sticky="nw", pady=(t.XS, 0))
        self.excluded_text = label(best.body, "", secondary=True, font=t.caption(), wraplength=960)
        self.excluded_text.grid(row=3, column=0, columnspan=4, sticky="w", pady=(t.M, 0))

        # --- ranking table -----------------------------------------------------------
        ranking = Card(self, "Ranking", code="R3",
                       subtitle="Scores: best coating on each criterion = 100, others in proportion. "
                                "Data shows the least reliable value used in each row.")
        ranking.grid(row=3, column=0, sticky="ew", padx=t.XL, pady=(t.M, 0))
        ranking.body.grid_columnconfigure(0, weight=1)
        cols = ("Rank", "Coating", "Corrosion (mm/y)", "Wear (mm³)", "Cost (Rs)",
                "Corrosion score", "Wear score", "Cost score", "Total", "Data", "Thickness")
        self.table = Table(ranking.body, cols,
                           {"Rank": 50, "Coating": 95, "Corrosion (mm/y)": 120, "Wear (mm³)": 90,
                            "Cost (Rs)": 80, "Corrosion score": 115, "Wear score": 90,
                            "Cost score": 90, "Total": 60, "Data": 100, "Thickness": 110},
                           height=8)
        self.table.grid(row=0, column=0, columnspan=4, sticky="ew")

        # --- charts ----------------------------------------------------------------
        chart_card = Card(self, "Comparison charts", code="R4",
                          subtitle="Coatings suited to the selected substrate and environment. "
                                   "Hover a bar for its value; hatched bars use illustrative data.")
        chart_card.grid(row=4, column=0, sticky="ew", padx=t.XL, pady=(t.M, 0))
        chart_card.body.grid_columnconfigure(0, weight=1)
        self.chart_switch = segmented(chart_card.body, list(CHARTS),
                                      command=lambda _v: self._draw_chart())
        self.chart_switch.set("Scores")
        self.chart_switch.grid(row=0, column=0, sticky="w", pady=(0, t.S))
        self.chart = ChartView(chart_card.body, height=390)
        self.chart.grid(row=1, column=0, columnspan=4, sticky="ew")

        # --- report -----------------------------------------------------------------
        report = Card(self, "PDF report", code="R5",
                      subtitle="Selection, inputs, all calculation results, ranking, charts, "
                               "recommendation, data sources and limitations.")
        report.grid(row=5, column=0, sticky="ew", padx=t.XL, pady=(t.M, t.XL))
        actions = ctk.CTkFrame(report.body, fg_color="transparent")
        actions.grid(row=0, column=0, columnspan=3, sticky="w")
        primary_button(actions, "Export PDF report…", self._export, width=180).pack(side="left")
        self.open_button = secondary_button(actions, "Open report", self._open_report, width=130)
        self.report_status = StatusLabel(report.body)
        self.report_status.grid(row=1, column=0, columnspan=3, sticky="w", pady=(t.S, 0))
        self._report_path = None

    # --- weights ---------------------------------------------------------------------
    def _update_slider_label(self, name):
        self.slider_values[name].configure(text=f"{self.sliders[name].get():.0f}%")

    def _reset_weights(self):
        preset = APPLICATION_WEIGHTS[self.app.selection["application"]]
        for name in CRITERIA:
            self.sliders[name].set(preset[name] * 100)
            self._update_slider_label(name)
        self.run_ranking()

    def _weights(self):
        return {name: self.sliders[name].get() for name in CRITERIA}

    # --- ranking ---------------------------------------------------------------------
    def run_ranking(self):
        app = self.app
        try:
            engine = OptimizationEngine(
                app.coatings, substrate=app.selection["substrate"],
                environment=app.selection["environment"], weights=self._weights(),
                area_m2=self.area.get(), thickness=self.thickness.get(),
                include_illustrative=bool(self.include_illustrative.get()),
                user_data=app.db.user_data(app.selection["environment"]))
            ranking = engine.run()
        except InputError as error:
            self.settings_status.show(str(error), "error")
            return
        self.settings_status.clear()
        app.engine = engine

        winner = None if ranking.empty else ranking.iloc[0]["Coating"]
        self.best_name.configure(text=winner or "No ranking")
        if self._tile_for != winner:
            for widget in self.best_tile.winfo_children():
                widget.destroy()
            if winner:
                coating = next(c for c in app.coatings if c.name == winner)
                index = [c.name for c in app.coatings].index(winner) + 1
                tile = CoatingTile(self.best_tile, coating, index, width=150, height=150)
                tile.set_state(selected=True)
                tile.pack()
            self._tile_for = winner
        self.best_text.configure(text=engine.explanation())
        self.excluded_text.configure(
            text="Not ranked: " + "; ".join(f"{n} ({r})" for n, r in engine.excluded)
            if engine.excluded else "")

        rows = []
        for _, r in ranking.iterrows():
            labels = {r[f"{n}_data"] for n in CRITERIA if engine.weights[n] > 0}
            data = "illustrative" if "illustrative" in labels else ", ".join(sorted(labels))
            thickness = {True: "In range", False: "Outside range", None: "No range"}[r["thickness_ok"]]
            rows.append((r["Rank"], r["Coating"], fmt(r["corrosion"]), fmt(r["wear"]),
                         fmt(r["cost"]), fmt(r["corrosion_score"], 3), fmt(r["wear_score"], 3),
                         fmt(r["cost_score"], 3), f"{r['total_score']:.1f}", data, thickness))
        self.table.set_rows(rows)
        self._draw_chart()

    # --- charts ----------------------------------------------------------------------
    def chart_figure(self, name, mode=None):
        """Build one chart (also used by the report in light mode)."""
        app, mode = self.app, mode or t.mode()
        coatings = app.suitable_coatings()
        user_data = app.db.user_data(app.selection["environment"])
        if name == "Scores":
            engine = app.engine
            ranking = engine.ranking if engine else None
            weights = engine.weights if engine else {n: 1 / 3 for n in CRITERIA}
            return charts.score_chart(ranking, weights, mode=mode)
        if name == "Hardness":
            return charts.hardness_chart(coatings, mode=mode)
        if name == "Corrosion":
            return charts.corrosion_chart(coatings, app.selection["environment"], user_data, mode=mode)
        if name == "Wear":
            return charts.wear_chart(coatings, REFERENCE_LOAD_N, REFERENCE_DISTANCE_M,
                                     user_data, mode=mode)
        coating = app.current_coating()
        try:
            analyzer = ThicknessAnalyzer(coating, self.thickness.get(), "um", self.area.get())
            r = analyzer.calculate()
            x, y = analyzer.cost_curve(coating.price.value)
            return charts.thickness_cost_chart(x, y, coating.name, r["thickness_um"],
                                               r["mass_kg"] * coating.price.value, mode=mode,
                                               category=coating.category)
        except InputError:
            return charts.thickness_cost_chart([0], [0], coating.name, mode=mode)

    def _draw_chart(self):
        self.chart.show(self.chart_figure(self.chart_switch.get()))

    # --- report ----------------------------------------------------------------------
    def _export(self):
        if self.app.engine is None:
            self.run_ranking()
        sel = self.app.selection
        default = f"SurfaceCoat_{sel['coating']}_{sel['substrate']}.pdf".replace(" ", "_")
        path = filedialog.asksaveasfilename(defaultextension=".pdf", initialfile=default,
                                            filetypes=[("PDF", "*.pdf")])
        if not path:
            return
        try:
            ReportGenerator(
                selection=dict(sel), coating=self.app.current_coating(),
                substrate=self.app.current_substrate(), analyses=self.app.analyses,
                engine=self.app.engine, sources=self.app.db.sources_dataframe(),
                measurements=self.app.db.measurements_dataframe(),
                charts={name: self.chart_figure(name, mode="light") for name in CHARTS},
                cross_section=self._cross_section_image(),
            ).generate(path)
        except OSError as error:   # includes PermissionError (file open in a PDF viewer)
            self.report_status.show(f"Could not save the report: {error}", "error")
            return
        self._report_path = path
        self.report_status.show(f"Saved to {path}", "success")
        self.open_button.pack(side="left", padx=(t.S, 0))

    def _cross_section_image(self):
        coating = self.app.current_coating()
        thickness, status = self.app.display_thickness(coating)
        return graphics.cross_section(coating, thickness, self.app.current_substrate(),
                                      self.app.selection["environment"], status, mode="light")

    def _open_report(self):
        if self._report_path and os.path.exists(self._report_path):
            os.startfile(self._report_path)

    # --- refresh ---------------------------------------------------------------------
    def refresh(self):
        sel = self.app.selection
        self.header.subtitle.configure(
            text=f"Ranking coatings for {sel['substrate']}   ·   {sel['environment']} "
                 f"environment   ·   {sel['application']}")
        if self._weights_for != sel["application"]:
            self._weights_for = sel["application"]
            self._reset_weights()   # also runs the ranking
        else:
            self.run_ranking()

    def on_theme_change(self):
        self.run_ranking()
