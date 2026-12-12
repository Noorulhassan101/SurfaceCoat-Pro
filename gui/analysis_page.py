"""
Analysis page: thickness, corrosion, wear and cost calculators.

Inputs are pre-filled from the selected coating (density, hardness, wear
coefficient, price) and can be overwritten.  Corrosion and wear results can
be saved as the user's own measurements (labelled experimental).
"""

import customtkinter as ctk

from core.base import InputError
from core.corrosion import CorrosionAnalyzer
from core.cost import CostCalculator
from core.thickness import ThicknessAnalyzer
from core.wear import WearAnalyzer
from gui import theme as t
from gui.dashboard import Page
from gui.widgets import (Card, ChartView, FormRow, StatusLabel, entry, fmt, label,
                         page_header, primary_button, secondary_button, segmented)
from visualization.charts import thickness_cost_chart

TABS = ("Thickness", "Corrosion", "Wear", "Cost")


class ResultPanel(Card):
    """Card showing one headline number and a list of detail rows."""

    def __init__(self, master, title):
        super().__init__(master, title)
        self.headline_caption = label(self.body, "Enter values and press Calculate.",
                                      secondary=True, font=t.caption())
        self.headline_caption.grid(row=0, column=0, columnspan=2, sticky="w")
        self.headline = label(self.body, "", font=t.font(30, "bold", display=True))
        self.headline.grid(row=1, column=0, columnspan=2, sticky="w")
        self.details = ctk.CTkFrame(self.body, fg_color="transparent")
        self.details.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(t.S, 0))
        self.details.grid_columnconfigure(1, weight=1)
        self.status = StatusLabel(self.body)
        self.status.grid(row=3, column=0, columnspan=2, sticky="w", pady=(t.S, 0))

    def show(self, caption, value, rows, status=None):
        self.headline_caption.configure(text=caption)
        self.headline.configure(text=value)
        for widget in self.details.winfo_children():
            widget.destroy()
        for i, (key, val) in enumerate(rows):
            label(self.details, key, secondary=True).grid(row=i, column=0, sticky="w",
                                                          padx=(0, t.L), pady=1)
            label(self.details, val).grid(row=i, column=1, sticky="w", pady=1)
        if status:
            self.status.show(status[1], status[0])
        else:
            self.status.clear()

    def error(self, message):
        self.status.show(message, "error")


class AnalysisPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app)
        self._prefilled_for = None
        self.header = page_header(self, "Analysis", "")
        self.header.grid(row=0, column=0, sticky="ew", padx=t.XL, pady=(t.XL, t.M))

        self.tabs = segmented(self, list(TABS), command=self._show_tab)
        self.tabs.grid(row=1, column=0, sticky="w", padx=t.XL, pady=(0, t.M))

        self.frames = {}
        for name in TABS:
            frame = ctk.CTkFrame(self, fg_color="transparent")
            frame.grid_columnconfigure(0, weight=2, uniform="cols")
            frame.grid_columnconfigure(1, weight=3, uniform="cols")
            self.frames[name] = frame
        self._build_thickness(self.frames["Thickness"])
        self._build_corrosion(self.frames["Corrosion"])
        self._build_wear(self.frames["Wear"])
        self._build_cost(self.frames["Cost"])
        self.tabs.set("Thickness")
        self._show_tab("Thickness")

    def _show_tab(self, name):
        for key, frame in self.frames.items():
            if key == name:
                frame.grid(row=2, column=0, sticky="nsew", padx=t.XL, pady=(0, t.XL))
            else:
                frame.grid_remove()

    @staticmethod
    def _unit_switch(master, row, values):
        label(master, "Unit").grid(row=row, column=0, sticky="w", pady=t.XS)
        switch = segmented(master, list(values))
        switch.set(values[0])
        switch.grid(row=row, column=1, sticky="w", pady=t.XS)
        return switch

    # --- thickness ------------------------------------------------------------------
    def _build_thickness(self, frame):
        form = Card(frame, "Thickness input",
                    "Checked against the coating's typical range.")
        form.grid(row=0, column=0, sticky="nsew", padx=(0, t.S))
        b = form.body
        self.t_value = FormRow(b, 0, "Thickness", "")
        self.t_unit = self._unit_switch(b, 1, ("µm", "mm"))
        self.t_area = FormRow(b, 2, "Surface area", "m²")
        self.t_value.set(25.0)
        self.t_area.set(1.0)
        primary_button(b, "Calculate", self._calc_thickness, width=120).grid(
            row=3, column=0, sticky="w", pady=(t.M, 0))

        right = ctk.CTkFrame(frame, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        self.t_result = ResultPanel(right, "Result")
        self.t_result.grid(row=0, column=0, sticky="ew")
        chart_card = Card(right)
        chart_card.grid(row=1, column=0, sticky="ew", pady=(t.M, 0))
        chart_card.body.grid_columnconfigure(0, weight=1)
        self.t_chart = ChartView(chart_card.body, height=340)
        self.t_chart.grid(row=0, column=0, columnspan=3, sticky="ew")

    def _calc_thickness(self):
        coating = self.app.current_coating()
        unit = "um" if self.t_unit.get() == "µm" else "mm"
        analyzer = ThicknessAnalyzer(coating, self.t_value.get(), unit, self.t_area.get())
        try:
            r = analyzer.calculate()
        except InputError as error:
            self.t_result.error(str(error))
            return
        kind = {"ok": "success", "outside": "warning", "no_data": "info"}[r["range_status"]]
        self.t_result.show(
            f"Material required for {coating.name}", f"{fmt(r['mass_kg'])} kg",
            [("Thickness", f"{r['thickness_um']:g} µm  =  {r['thickness_mm']:g} mm"),
             ("Surface area", f"{r['area_m2']:g} m²"),
             ("Coating volume", f"{fmt(r['volume_cm3'])} cm³  ({fmt(r['volume_m3'])} m³)"),
             ("Density used", f"{coating.density.value:g} g/cm³ ({coating.density.data_type})")],
            (kind, r["range_message"]))
        self.app.analyses["thickness"] = analyzer
        self._draw_thickness_chart()

    def _draw_thickness_chart(self):
        analyzer = self.app.analyses.get("thickness")
        if not analyzer or not analyzer.result:
            return
        coating = analyzer.coating
        price = coating.price.value
        x, y = analyzer.cost_curve(price)
        r = analyzer.result
        selected_cost = r["mass_kg"] * price
        self.t_chart.show(thickness_cost_chart(x, y, coating.name, r["thickness_um"],
                                               selected_cost, mode=t.mode()))

    # --- corrosion ------------------------------------------------------------------
    def _build_corrosion(self, frame):
        form = Card(frame, "Weight-loss test", "CR = (K × W) / (A × T × D),  "
                                               "K = 87 600 for mm/year")
        form.grid(row=0, column=0, sticky="nsew", padx=(0, t.S))
        b = form.body
        self.c_wi = FormRow(b, 0, "Initial weight", "g")
        self.c_wf = FormRow(b, 1, "Final weight", "g")
        self.c_area = FormRow(b, 2, "Surface area", "cm²")
        self.c_time = FormRow(b, 3, "Exposure time", "hours")
        self.c_density = FormRow(b, 4, "Material density", "g/cm³")
        primary_button(b, "Calculate", self._calc_corrosion, width=120).grid(
            row=5, column=0, sticky="w", pady=(t.M, 0))

        right = ctk.CTkFrame(frame, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        self.c_result = ResultPanel(right, "Result")
        self.c_result.grid(row=0, column=0, sticky="ew")

        save = Card(right, "Save as my measurement",
                    "Stores the corrosion rate for the selected coating and environment, "
                    "labelled experimental. It is then used in the ranking.")
        save.grid(row=1, column=0, sticky="ew", pady=(t.M, 0))
        self.c_conditions = FormRow(save.body, 0, "Test conditions", width=300)
        self.c_conditions.widget.configure(placeholder_text="e.g. 3.5% NaCl immersion, 25 °C")
        secondary_button(save.body, "Save measurement", self._save_corrosion, width=160).grid(
            row=1, column=0, sticky="w", pady=(t.S, 0))
        self.c_save_status = StatusLabel(save.body)
        self.c_save_status.grid(row=2, column=0, columnspan=3, sticky="w")

    def _calc_corrosion(self):
        analyzer = CorrosionAnalyzer(self.c_wi.get(), self.c_wf.get(), self.c_area.get(),
                                     self.c_time.get(), self.c_density.get())
        try:
            r = analyzer.calculate()
        except InputError as error:
            self.c_result.error(str(error))
            return
        env = self.app.selection["environment"]
        reference = self.app.current_coating().corrosion_rate(env)
        status = None
        if reference:
            status = ("info", f"Database value for {self.app.current_coating().name} "
                              f"({env}): {reference.value:g} mm/year ({reference.data_type}).")
        self.c_result.show(
            "Corrosion rate", f"{fmt(r['corrosion_rate_mm_y'])} mm/year",
            [("Weight loss W", f"{fmt(r['weight_loss_g'])} g"),
             ("Area A", f"{r['area_cm2']:g} cm²"),
             ("Time T", f"{r['time_hours']:g} h  ({r['time_hours'] / 24:g} days)"),
             ("Density D", f"{r['density_g_cm3']:g} g/cm³"),
             ("Rate", f"{fmt(r['corrosion_rate_mm_y'] * 1000)} µm/year")],
            status)
        self.app.analyses["corrosion"] = analyzer

    def _save_corrosion(self):
        analyzer = self.app.analyses.get("corrosion")
        if not analyzer or not analyzer.result:
            self.c_save_status.show("Calculate a corrosion rate first.", "warning")
            return
        coating, env = self.app.selection["coating"], self.app.selection["environment"]
        self.app.db.add_measurement(coating, "corrosion", analyzer.result["corrosion_rate_mm_y"],
                                    environment=env, conditions=self.c_conditions.get())
        self.c_save_status.show(f"Saved for {coating} ({env}).", "success")
        self.app.reload_materials()

    # --- wear -----------------------------------------------------------------------
    def _build_wear(self, frame):
        form = Card(frame, "Archard wear equation", "V = (Kw × F × L) / H")
        form.grid(row=0, column=0, sticky="nsew", padx=(0, t.S))
        b = form.body
        self.w_k = FormRow(b, 0, "Wear coefficient Kw", "dimensionless")
        self.w_load = FormRow(b, 1, "Applied load F", "N")
        self.w_distance = FormRow(b, 2, "Sliding distance L", "m")
        self.w_hardness = FormRow(b, 3, "Hardness H", "")
        self.w_unit = self._unit_switch(b, 4, ("HV", "GPa"))
        self.w_load.set(10.0)
        self.w_distance.set(1000.0)
        primary_button(b, "Calculate", self._calc_wear, width=120).grid(
            row=5, column=0, sticky="w", pady=(t.M, 0))

        right = ctk.CTkFrame(frame, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        self.w_result = ResultPanel(right, "Result")
        self.w_result.grid(row=0, column=0, sticky="ew")

        save = Card(right, "Save my measured wear",
                    "Enter the wear volume you measured at the load, distance and hardness "
                    "on the left. Kw = V × H / (F × L) is stored as experimental.")
        save.grid(row=1, column=0, sticky="ew", pady=(t.M, 0))
        self.w_measured = FormRow(save.body, 0, "Measured wear volume", "mm³")
        self.w_conditions = FormRow(save.body, 1, "Test conditions", width=300)
        self.w_conditions.widget.configure(placeholder_text="e.g. pin-on-disc, dry, steel ball")
        secondary_button(save.body, "Save measurement", self._save_wear, width=160).grid(
            row=2, column=0, sticky="w", pady=(t.S, 0))
        self.w_save_status = StatusLabel(save.body)
        self.w_save_status.grid(row=3, column=0, columnspan=3, sticky="w")

    def _calc_wear(self):
        analyzer = WearAnalyzer(self.w_k.get(), self.w_load.get(), self.w_distance.get(),
                                self.w_hardness.get(), self.w_unit.get())
        try:
            r = analyzer.calculate()
        except InputError as error:
            self.w_result.error(str(error))
            return
        self.w_result.show(
            "Estimated wear volume", f"{fmt(r['wear_volume_mm3'])} mm³",
            [("Wear volume", f"{fmt(r['wear_volume_m3'])} m³"),
             ("Kw", fmt(r["wear_coefficient"])),
             ("Load × distance", f"{r['load_n']:g} N × {r['distance_m']:g} m"),
             ("Hardness", f"{r['hardness']:g} {r['hardness_unit']}  =  {fmt(r['hardness_pa'])} Pa")])
        self.app.analyses["wear"] = analyzer

    def _save_wear(self):
        try:
            k = WearAnalyzer.coefficient_from_measurement(
                self.w_measured.get(), self.w_load.get(), self.w_distance.get(),
                self.w_hardness.get(), self.w_unit.get())
            if k >= 1:
                raise InputError("The measured volume gives Kw ≥ 1; check the inputs.")
        except InputError as error:
            self.w_save_status.show(str(error), "error")
            return
        coating = self.app.selection["coating"]
        conditions = (f"{self.w_conditions.get()} | F={self.w_load.get()} N, "
                      f"L={self.w_distance.get()} m").strip(" |")
        self.app.db.add_measurement(coating, "wear", k, conditions=conditions)
        self.w_save_status.show(f"Saved Kw = {k:.3g} for {coating}.", "success")
        self.app.reload_materials()

    # --- cost -----------------------------------------------------------------------
    def _build_cost(self, frame):
        form = Card(frame, "Coating cost", "Volume = A × t,  Mass = V × ρ,  "
                                           "Cost = Mass × price")
        form.grid(row=0, column=0, sticky="nsew", padx=(0, t.S))
        b = form.body
        self.k_area = FormRow(b, 0, "Surface area", "m²")
        self.k_thickness = FormRow(b, 1, "Coating thickness", "")
        self.k_unit = self._unit_switch(b, 2, ("µm", "mm"))
        self.k_density = FormRow(b, 3, "Material density", "g/cm³")
        self.k_price = FormRow(b, 4, "Price per kg", "Rs/kg")
        self.k_area.set(1.0)
        self.k_thickness.set(25.0)
        primary_button(b, "Calculate", self._calc_cost, width=120).grid(
            row=5, column=0, sticky="w", pady=(t.M, 0))
        self.k_result = ResultPanel(frame, "Result")
        self.k_result.grid(row=0, column=1, sticky="nsew")

    def _calc_cost(self):
        unit = "um" if self.k_unit.get() == "µm" else "mm"
        analyzer = CostCalculator(self.k_area.get(), self.k_thickness.get(), unit,
                                  self.k_density.get(), self.k_price.get())
        try:
            r = analyzer.calculate()
        except InputError as error:
            self.k_result.error(str(error))
            return
        self.k_result.show(
            "Estimated material cost", f"Rs {r['cost_rs']:,.2f}",
            [("Coating volume", f"{fmt(r['volume_m3'])} m³"),
             ("Material required", f"{fmt(r['mass_kg'])} kg"),
             ("Thickness", f"{r['thickness_um']:g} µm"),
             ("Price", f"Rs {r['price_rs_per_kg']:,.2f}/kg")],
            ("info", "Coating material only: excludes process, labour, preparation and waste."))
        self.app.analyses["cost"] = analyzer

    # --- refresh --------------------------------------------------------------------
    def refresh(self):
        c = self.app.current_coating()
        sel = self.app.selection
        self.header.winfo_children()[1].configure(
            text=f"{c.name} on {sel['substrate']}  ·  {sel['environment']} environment"
                 f"  ·  {sel['application']}")
        if self._prefilled_for != c.name or c.price.value != getattr(self, "_last_price", None):
            self.c_density.set(c.density.value)
            self.k_density.set(c.density.value)
            self.k_price.set(c.price.value)
            if c.hardness:
                self.w_hardness.set(c.hardness.value)
                self.w_unit.set("HV")
            if c.wear_coefficient:
                self.w_k.set(c.wear_coefficient.value)
            self._prefilled_for = c.name
            self._last_price = c.price.value

    def on_theme_change(self):
        self._draw_thickness_chart()
