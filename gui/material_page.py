"""
Materials page: selection dropdowns, the coating datasheet (properties with
data labels and sources), cross-section, thickness ranges, price editing,
the full material database and the user's own measurements.
"""

import customtkinter as ctk

from core.base import InputError
from database.seed_data import APPLICATIONS, ENVIRONMENTS
from gui import theme as t
from gui.dashboard import CrossSectionView, Page
from gui.widgets import (Card, CoatingTile, FormRow, StatusLabel, Table, eyebrow, fmt, label,
                         option_menu, page_header, primary_button, secondary_button)

PROPERTY_NAMES = {"density": "Density ρ", "hardness": "Hardness", "price": "Price",
                  "wear_coefficient": "Wear coefficient Kw"}


class MaterialPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app)
        page_header(self, "01", "Materials",
                    "Choose the substrate, coating, environment and application. "
                    "Every value shows its unit, data label and source.").grid(
            row=0, column=0, sticky="ew", padx=t.XL, pady=(t.XL, t.L))

        # --- selection ------------------------------------------------------
        sel = Card(self, "Selection", code="01",
                   subtitle="Substrate and environment filter the coatings that are offered.")
        sel.grid(row=1, column=0, sticky="ew", padx=t.XL)
        self.menus = {}
        options = (("Substrate", [s.name for s in app.substrates]),
                   ("Coating", [c.name for c in app.coatings]),
                   ("Environment", list(ENVIRONMENTS)),
                   ("Application", list(APPLICATIONS)))
        for i, (name, values) in enumerate(options):
            sel.body.grid_columnconfigure(i, weight=1, uniform="menu")
            eyebrow(sel.body, name).grid(row=0, column=i, sticky="w")
            menu = option_menu(sel.body, values, width=220,
                               command=lambda value, key=name.lower(): app.select(**{key: value}))
            menu.grid(row=1, column=i, sticky="w", pady=(t.XS, 0), padx=(0, t.S))
            self.menus[name.lower()] = menu
        self.filter_note = label(sel.body, "", secondary=True, font=t.caption())
        self.filter_note.grid(row=2, column=0, columnspan=4, sticky="w", pady=(t.S, 0))

        # --- datasheet + side column ---------------------------------------------
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.grid(row=2, column=0, sticky="ew", padx=t.XL, pady=(t.M, 0))
        row.grid_columnconfigure(0, weight=3)
        row.grid_columnconfigure(1, weight=2)

        self.sheet = Card(row, "Coating datasheet", code="02")
        self.sheet.grid(row=0, column=0, sticky="nsew", padx=(0, t.S))
        d = self.sheet.body
        d.grid_columnconfigure(1, weight=1)
        self.tile_holder = ctk.CTkFrame(d, fg_color="transparent")
        self.tile_holder.grid(row=0, column=0, sticky="nw", padx=(0, t.M))
        self._tile_for = None
        info = ctk.CTkFrame(d, fg_color="transparent")
        info.grid(row=0, column=1, sticky="nsew")
        self.kind_label = eyebrow(info, "", accent=True)
        self.kind_label.pack(fill="x")
        self.name_label = label(info, "", font=t.title())
        self.name_label.pack(fill="x")
        self.app_label = label(info, "", wraplength=420)
        self.app_label.pack(fill="x", pady=(t.XS, 0))
        self.suits_label = label(info, "", secondary=True, font=t.caption(), wraplength=420)
        self.suits_label.pack(fill="x", pady=(t.S, 0))
        self.notes_label = label(info, "", secondary=True, font=t.caption(), wraplength=420)
        self.notes_label.pack(fill="x", pady=(t.XS, 0))
        self.props = Table(d, ("Property", "Value", "Unit", "Data", "Source / conditions"),
                           {"Property": 175, "Value": 90, "Unit": 75, "Data": 90,
                            "Source / conditions": 300}, height=8)
        self.props.grid(row=1, column=0, columnspan=4, sticky="nsew", pady=(t.M, 0))

        side = ctk.CTkFrame(row, fg_color="transparent")
        side.grid(row=0, column=1, sticky="nsew")
        side.grid_columnconfigure(0, weight=1)

        section = Card(side, "Cross-section", code="03",
                       subtitle="Typical thickness; the Analysis page uses your own value.")
        section.grid(row=0, column=0, sticky="ew")
        holder = ctk.CTkFrame(section.body, fg_color="transparent", height=10)
        holder.grid(row=0, column=0, columnspan=4, sticky="ew")
        section.body.grid_columnconfigure(0, weight=1)
        self.section = CrossSectionView(holder, size=None)   # fills the card width
        self.section.pack(anchor="w")
        self.ranges = Table(section.body, ("Process", "Range (µm)", "Data"),
                            {"Process": 150, "Range (µm)": 90, "Data": 90}, height=2)
        self.ranges.grid(row=1, column=0, columnspan=4, sticky="ew", pady=(t.S, 0))

        price = Card(side, "Price", code="04", subtitle="Edit to use your own price (material only).")
        price.grid(row=1, column=0, sticky="ew", pady=(t.M, 0))
        self.price_row = FormRow(price.body, 0, "Price per kg", "Rs/kg")
        primary_button(price.body, "Save price", self._save_price, width=120).grid(
            row=1, column=0, sticky="w", pady=(t.S, 0))
        self.price_status = StatusLabel(price.body)
        self.price_status.grid(row=2, column=0, columnspan=3, sticky="w", pady=(t.XS, 0))

        # --- database ------------------------------------------------------------
        db_card = Card(self, "Material database", code="05",
                       subtitle="All coatings. Data columns show whether a value is published, "
                                "illustrative, estimated or user-entered.")
        db_card.grid(row=3, column=0, sticky="ew", padx=t.XL, pady=(t.M, 0))
        db_card.body.grid_columnconfigure(0, weight=1)
        cols = ("Coating", "Category", "Density (g/cm3)", "Density data", "Hardness (HV)",
                "Hardness data", "Price (Rs/kg)", "Price data", "Suits selection")
        self.database = Table(db_card.body, cols, {c: 105 for c in cols}, height=10)
        self.database.grid(row=0, column=0, columnspan=4, sticky="ew")

        # --- measurements ----------------------------------------------------------
        m_card = Card(self, "My measurements", code="06",
                      subtitle="Your own corrosion and wear results (labelled experimental). "
                               "Add them from the Analysis page.")
        m_card.grid(row=4, column=0, sticky="ew", padx=t.XL, pady=(t.M, t.XL))
        m_card.body.grid_columnconfigure(0, weight=1)
        mcols = ("ID", "Coating", "Type", "Value", "Unit", "Environment", "Conditions", "Date")
        self.measurements = Table(m_card.body, mcols,
                                  {"ID": 40, "Coating": 100, "Type": 80, "Value": 90,
                                   "Unit": 70, "Environment": 100, "Conditions": 240,
                                   "Date": 140}, height=5)
        self.measurements.grid(row=0, column=0, columnspan=4, sticky="ew")
        secondary_button(m_card.body, "Delete selected", self._delete_measurement,
                         width=140).grid(row=1, column=0, sticky="w", pady=(t.S, 0))
        self.m_status = StatusLabel(m_card.body)
        self.m_status.grid(row=2, column=0, sticky="w")

    # --- actions -------------------------------------------------------------------
    def _save_price(self):
        coating = self.app.current_coating()
        try:
            self.app.db.update_price(coating.name, self.price_row.get())
        except InputError as error:
            self.price_status.show(str(error), "error")
            return
        self.app.reload_materials()
        self.price_status.show(f"Saved your price for {coating.name}.", "success")

    def _delete_measurement(self):
        row = self.measurements.selected()
        if not row:
            self.m_status.show("Select a measurement first.", "warning")
            return
        self.app.db.delete_measurement(int(row[0]))
        self.m_status.show(f"Deleted measurement {row[0]}.", "success")
        self.app.reload_materials()

    # --- refresh --------------------------------------------------------------------
    def refresh(self):
        app, sel = self.app, self.app.selection
        suitable = [c.name for c in app.suitable_coatings()]
        self.menus["coating"].configure(values=suitable or ["(none)"])
        for key, menu in self.menus.items():
            menu.set(sel[key])
        self.filter_note.configure(
            text=f"{len(suitable)} of {len(app.coatings)} coatings suit "
                 f"{sel['substrate']} in the {sel['environment'].lower()} environment.")

        c = app.current_coating()
        if self._tile_for != (c.name, c.price.value):
            for widget in self.tile_holder.winfo_children():
                widget.destroy()
            index = [x.name for x in app.coatings].index(c.name) + 1
            CoatingTile(self.tile_holder, c, index, width=180, height=180, big=True).pack()
            self._tile_for = (c.name, c.price.value)
        self.kind_label.configure(text=c.kind().upper())
        self.name_label.configure(text=c.name)
        self.app_label.configure(text=c.applications)
        self.suits_label.configure(text=f"Substrates: {', '.join(c.substrates)}   ·   "
                                        f"Environments: {', '.join(c.environments)}")
        self.notes_label.configure(text=c.notes)

        rows = []
        for key, prop in (("density", c.density), ("hardness", c.hardness),
                          ("price", c.price), ("wear_coefficient", c.wear_coefficient)):
            if prop is not None:
                source = prop.source + (f" ({prop.conditions})" if prop.conditions else "")
                rows.append((PROPERTY_NAMES[key], fmt(prop.value), prop.unit, prop.data_type, source))
        for env in ENVIRONMENTS:
            prop = c.corrosion_rate(env)
            if prop is None:
                rows.append((f"Corrosion rate, {env}", "—", "mm/year", "no data",
                             "No comparable weight-loss data"))
            else:
                rows.append((f"Corrosion rate, {env}", fmt(prop.value), prop.unit,
                             prop.data_type, f"{prop.source} ({prop.conditions})"))
        self.props.set_rows(rows)

        thickness, status = app.display_thickness(c)
        self.section.update_view(c, thickness, app.current_substrate(), sel["environment"], status)
        self.ranges.set_rows([(r.process, f"{r.min_um:g}-{r.max_um:g}", r.data_type)
                              for r in c.thickness_ranges])
        self.price_row.set(c.price.value if c.price else "")

        df = app.db.materials_dataframe()
        df["Suits selection"] = df["Coating"].map(lambda n: "Yes" if n in suitable else "No")
        self.database.set_rows(df[list(self.database.tree["columns"])].map(fmt).values.tolist())

        mdf = app.db.measurements_dataframe()
        self.measurements.set_rows(
            mdf[["ID", "Coating", "Type", "Value", "Unit", "Environment", "Conditions",
                 "Date"]].map(fmt).values.tolist())
