"""
SQLite database layer.

Creates the database on first run, fills it with the seed data, and converts
rows into ``CoatingMaterial`` / ``Substrate`` objects or pandas DataFrames.

Tables
------
materials         one row per coating
properties        density, hardness, price, wear coefficient (value, unit,
                  data label, source, test conditions)
corrosion_data    corrosion rate per coating and environment
thickness_ranges  typical thickness per coating and deposition process
substrates        Steel, Aluminum
measurements      the user's own corrosion / wear results (experimental)
"""

import os
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from core.base import InputError, require_number
from core.material import (EXPERIMENTAL, USER, CoatingMaterial, PropertyValue,
                           Substrate, ThicknessRange)
from database import seed_data

SCHEMA = """
CREATE TABLE IF NOT EXISTS materials (
    id           INTEGER PRIMARY KEY,
    name         TEXT UNIQUE NOT NULL,
    category     TEXT NOT NULL,
    applications TEXT,
    substrates   TEXT,          -- comma-separated substrate names
    environments TEXT,          -- comma-separated environment names
    notes        TEXT
);
CREATE TABLE IF NOT EXISTS properties (
    material_id INTEGER NOT NULL REFERENCES materials(id),
    property    TEXT NOT NULL,  -- density | hardness | price | wear_coefficient
    value       REAL NOT NULL,
    unit        TEXT NOT NULL,
    data_type   TEXT NOT NULL,
    source      TEXT,
    conditions  TEXT,
    PRIMARY KEY (material_id, property)
);
CREATE TABLE IF NOT EXISTS corrosion_data (
    material_id INTEGER NOT NULL REFERENCES materials(id),
    environment TEXT NOT NULL,
    rate        REAL NOT NULL,
    unit        TEXT NOT NULL DEFAULT 'mm/year',
    data_type   TEXT NOT NULL,
    source      TEXT,
    conditions  TEXT,
    PRIMARY KEY (material_id, environment)
);
CREATE TABLE IF NOT EXISTS thickness_ranges (
    material_id INTEGER NOT NULL REFERENCES materials(id),
    process     TEXT NOT NULL,
    min_um      REAL NOT NULL,
    max_um      REAL NOT NULL,
    data_type   TEXT NOT NULL,
    source      TEXT
);
CREATE TABLE IF NOT EXISTS substrates (
    id              INTEGER PRIMARY KEY,
    name            TEXT UNIQUE NOT NULL,
    density         REAL NOT NULL,
    density_type    TEXT NOT NULL,
    density_source  TEXT,
    hardness        REAL,
    hardness_type   TEXT,
    hardness_source TEXT,
    description     TEXT
);
CREATE TABLE IF NOT EXISTS measurements (
    id          INTEGER PRIMARY KEY,
    material_id INTEGER NOT NULL REFERENCES materials(id),
    kind        TEXT NOT NULL,  -- corrosion | wear
    value       REAL NOT NULL,  -- corrosion rate (mm/year) or wear coefficient
    unit        TEXT NOT NULL,
    environment TEXT,
    conditions  TEXT,
    source      TEXT,
    data_type   TEXT NOT NULL DEFAULT 'experimental',
    created_at  TEXT NOT NULL
);
"""


def default_db_path():
    """
    Where the database file lives.

    When running from source it sits next to this file.  In the packaged
    .exe it goes to %LOCALAPPDATA%\\SurfaceCoatPro so it stays writable.
    """
    if getattr(sys, "frozen", False):
        folder = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "SurfaceCoatPro"
        folder.mkdir(parents=True, exist_ok=True)
        return folder / "surfacecoat.db"
    return Path(__file__).resolve().parent / "surfacecoat.db"


class Database:
    def __init__(self, path=None):
        self.path = str(path or default_db_path())
        self._conn = sqlite3.connect(self.path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(SCHEMA)
        if self._is_empty():
            self.seed()

    def close(self):
        self._conn.close()

    def _is_empty(self):
        return self._conn.execute("SELECT COUNT(*) FROM materials").fetchone()[0] == 0

    def _material_id(self, name):
        row = self._conn.execute("SELECT id FROM materials WHERE name = ?", (name,)).fetchone()
        if row is None:
            raise InputError(f"Unknown coating: {name}")
        return row["id"]

    # --- seeding --------------------------------------------------------------
    def seed(self):
        """Load the initial materials from seed_data.py."""
        with self._conn:
            for s in seed_data.SUBSTRATES:
                self._conn.execute(
                    "INSERT INTO substrates (name, density, density_type, density_source, "
                    "hardness, hardness_type, hardness_source, description) "
                    "VALUES (:name, :density, :density_type, :density_source, "
                    ":hardness, :hardness_type, :hardness_source, :description)", s)

            for c in seed_data.COATINGS:
                cur = self._conn.execute(
                    "INSERT INTO materials (name, category, applications, substrates, "
                    "environments, notes) VALUES (?, ?, ?, ?, ?, ?)",
                    (c["name"], c["category"], c["applications"], ",".join(c["substrates"]),
                     ",".join(c["environments"]), c["notes"]))
                mid = cur.lastrowid
                for prop in ("density", "hardness", "price", "wear_coefficient"):
                    p = c[prop]
                    self._conn.execute(
                        "INSERT INTO properties VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (mid, prop, p["value"], p["unit"], p["data_type"],
                         p["source"], p["conditions"]))
                for env, p in c["corrosion"].items():
                    self._conn.execute(
                        "INSERT INTO corrosion_data VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (mid, env, p["value"], p["unit"], p["data_type"],
                         p["source"], p["conditions"]))
                for process, low, high, data_type, source in c["thickness"]:
                    self._conn.execute(
                        "INSERT INTO thickness_ranges VALUES (?, ?, ?, ?, ?, ?)",
                        (mid, process, low, high, data_type, source))

    # --- objects ---------------------------------------------------------------
    @staticmethod
    def _prop(row):
        return PropertyValue(row["value"], row["unit"], row["data_type"],
                             row["source"] or "", row["conditions"] or "")

    def load_coatings(self):
        """All coatings as CoatingMaterial objects."""
        coatings = []
        for m in self._conn.execute("SELECT * FROM materials ORDER BY id"):
            props = {r["property"]: self._prop(r) for r in self._conn.execute(
                "SELECT * FROM properties WHERE material_id = ?", (m["id"],))}
            corrosion = {r["environment"]: PropertyValue(
                r["rate"], r["unit"], r["data_type"], r["source"] or "", r["conditions"] or "")
                for r in self._conn.execute(
                    "SELECT * FROM corrosion_data WHERE material_id = ?", (m["id"],))}
            ranges = [ThicknessRange(r["process"], r["min_um"], r["max_um"],
                                     r["data_type"], r["source"] or "")
                      for r in self._conn.execute(
                          "SELECT * FROM thickness_ranges WHERE material_id = ?", (m["id"],))]
            coatings.append(CoatingMaterial(
                m["name"], m["category"], props["density"], props.get("hardness"),
                applications=m["applications"] or "",
                price=props.get("price"),
                wear_coefficient=props.get("wear_coefficient"),
                thickness_ranges=ranges,
                corrosion_rates=corrosion,
                substrates=[s for s in (m["substrates"] or "").split(",") if s],
                environments=[e for e in (m["environments"] or "").split(",") if e],
                notes=m["notes"] or ""))
        return coatings

    def load_substrates(self):
        substrates = []
        for r in self._conn.execute("SELECT * FROM substrates ORDER BY id"):
            density = PropertyValue(r["density"], "g/cm3", r["density_type"], r["density_source"] or "")
            hardness = None
            if r["hardness"] is not None:
                hardness = PropertyValue(r["hardness"], "HV", r["hardness_type"], r["hardness_source"] or "")
            substrates.append(Substrate(r["name"], density, hardness, r["description"] or ""))
        return substrates

    # --- DataFrames (pandas) -----------------------------------------------------
    def materials_dataframe(self):
        """One row per coating with its main properties and data labels."""
        query = """
            SELECT m.name AS Coating, m.category AS Category,
                   d.value AS "Density (g/cm3)", d.data_type AS "Density data",
                   h.value AS "Hardness (HV)",   h.data_type AS "Hardness data",
                   p.value AS "Price (Rs/kg)",   p.data_type AS "Price data",
                   m.applications AS Applications
            FROM materials m
            LEFT JOIN properties d ON d.material_id = m.id AND d.property = 'density'
            LEFT JOIN properties h ON h.material_id = m.id AND h.property = 'hardness'
            LEFT JOIN properties p ON p.material_id = m.id AND p.property = 'price'
            ORDER BY m.id
        """
        return pd.read_sql_query(query, self._conn)

    def sources_dataframe(self):
        """Every stored value with its unit, label, source and conditions."""
        query = """
            SELECT m.name AS Coating, p.property AS Property, p.value AS Value,
                   p.unit AS Unit, p.data_type AS Data, p.source AS Source,
                   p.conditions AS Conditions
            FROM properties p JOIN materials m ON m.id = p.material_id
            UNION ALL
            SELECT m.name, 'corrosion (' || c.environment || ')', c.rate, c.unit,
                   c.data_type, c.source, c.conditions
            FROM corrosion_data c JOIN materials m ON m.id = c.material_id
            ORDER BY 1, 2
        """
        return pd.read_sql_query(query, self._conn)

    # --- user edits ----------------------------------------------------------------
    def update_price(self, coating_name, price_rs_per_kg):
        """Save the user's own price (label changes from 'estimated' to 'user')."""
        price = require_number(price_rs_per_kg, "Price per kg")
        with self._conn:
            self._conn.execute(
                "UPDATE properties SET value = ?, data_type = ?, source = ? "
                "WHERE material_id = ? AND property = 'price'",
                (price, USER, "Entered by user", self._material_id(coating_name)))

    def add_measurement(self, coating_name, kind, value, *, environment=None,
                        conditions="", source="User measurement"):
        """
        Store the user's own result, labelled experimental.

        kind 'corrosion': value is a corrosion rate in mm/year (needs environment)
        kind 'wear':      value is a dimensionless wear coefficient Kw
        """
        if kind not in ("corrosion", "wear"):
            raise InputError("Measurement type must be corrosion or wear.")
        number = require_number(value, "Measured value")
        if kind == "corrosion" and environment not in seed_data.ENVIRONMENTS:
            raise InputError("Choose the environment the corrosion test represents.")
        unit = "mm/year" if kind == "corrosion" else "-"
        with self._conn:
            cur = self._conn.execute(
                "INSERT INTO measurements (material_id, kind, value, unit, environment, "
                "conditions, source, data_type, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (self._material_id(coating_name), kind, number, unit, environment,
                 conditions, source or "User measurement", EXPERIMENTAL,
                 datetime.now().isoformat(sep=" ", timespec="minutes")))
        return cur.lastrowid

    def delete_measurement(self, measurement_id):
        with self._conn:
            self._conn.execute("DELETE FROM measurements WHERE id = ?", (measurement_id,))

    def measurements_dataframe(self):
        query = """
            SELECT ms.id AS ID, m.name AS Coating, ms.kind AS Type, ms.value AS Value,
                   ms.unit AS Unit, ms.environment AS Environment,
                   ms.conditions AS Conditions, ms.source AS Source,
                   ms.data_type AS Data, ms.created_at AS Date
            FROM measurements ms JOIN materials m ON m.id = ms.material_id
            ORDER BY ms.id DESC
        """
        return pd.read_sql_query(query, self._conn)

    def user_data(self, environment):
        """
        Latest user measurement per coating, in the form OptimizationEngine
        expects.  Corrosion results only count for the selected environment.
        """
        data = {}
        rows = self._conn.execute(
            "SELECT m.name, ms.* FROM measurements ms JOIN materials m ON m.id = ms.material_id "
            "ORDER BY ms.id")  # later rows overwrite earlier ones -> latest wins
        for r in rows:
            if r["kind"] == "corrosion" and r["environment"] != environment:
                continue
            key = "corrosion" if r["kind"] == "corrosion" else "wear_coefficient"
            data.setdefault(r["name"], {})[key] = PropertyValue(
                r["value"], r["unit"], EXPERIMENTAL, r["source"] or "User measurement",
                r["environment"] or r["conditions"] or "")
        return data
