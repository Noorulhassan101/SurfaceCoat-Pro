"""
Thickness analysis.

Converts thickness between um and mm, validates it against the coating's
typical range, and calculates the coating volume and material mass for a
given surface area.

    1 mm = 1000 um
    Volume (m3) = Area (m2) x Thickness (m)
    Mass (kg)   = Volume (m3) x Density (kg/m3)
"""

import numpy as np

from core.base import Analyzer, InputError, require_number

UM_PER_MM = 1000.0
UNITS = ("um", "mm")


def to_micrometres(value, unit):
    """Convert a thickness in 'um' or 'mm' to micrometres."""
    if unit == "um":
        return value
    if unit == "mm":
        return value * UM_PER_MM
    raise InputError(f"Unknown thickness unit: {unit}")


def to_millimetres(value_um):
    return value_um / UM_PER_MM


class ThicknessAnalyzer(Analyzer):
    title = "Thickness Analysis"

    def __init__(self, coating, thickness, unit="um", area_m2=1.0):
        super().__init__()
        self.coating = coating
        self.thickness = thickness
        self.unit = unit
        self.area_m2 = area_m2

    def validate(self):
        """
        Check the entered thickness against the coating's typical ranges.

        Returns (status, message, matching_ranges) where status is
        'ok', 'outside' or 'no_data'.
        """
        thickness_um = to_micrometres(
            require_number(self.thickness, "Thickness"), self.unit)
        ranges = self.coating.thickness_ranges
        if not ranges:
            return "no_data", "No typical thickness range is available for this coating.", []
        matching = [r for r in ranges if r.contains(thickness_um)]
        if matching:
            processes = ", ".join(r.process for r in matching)
            return "ok", f"Within the typical range for: {processes}.", matching
        allowed = "; ".join(f"{r.process} {r.min_um:g}-{r.max_um:g} um" for r in ranges)
        return "outside", f"Outside the typical range ({allowed}).", []

    def calculate(self):
        thickness = require_number(self.thickness, "Thickness")
        area = require_number(self.area_m2, "Surface area")
        thickness_um = to_micrometres(thickness, self.unit)
        thickness_m = thickness_um * 1e-6
        volume_m3 = area * thickness_m
        mass_kg = volume_m3 * self.coating.density_kg_m3
        status, message, _ = self.validate()
        return self._store({
            "coating": self.coating.name,
            "thickness_um": thickness_um,
            "thickness_mm": to_millimetres(thickness_um),
            "area_m2": area,
            "volume_m3": volume_m3,
            "volume_cm3": volume_m3 * 1e6,
            "mass_kg": mass_kg,
            "range_status": status,
            "range_message": message,
        })

    def cost_curve(self, price_rs_per_kg, points=50):
        """
        Thickness vs. estimated material cost over the coating's typical range.

        Returns two numpy arrays: thickness (um) and cost (Rs).
        Cost is linear in thickness: Cost = Area x t x Density x Price.
        """
        area = require_number(self.area_m2, "Surface area")
        price = require_number(price_rs_per_kg, "Price per kg")
        ranges = self.coating.thickness_ranges
        if ranges:
            low = min(r.min_um for r in ranges)
            high = max(r.max_um for r in ranges)
        else:
            centre = to_micrometres(require_number(self.thickness, "Thickness"), self.unit)
            low, high = centre * 0.5, centre * 1.5
        thickness_um = np.linspace(low, high, points)
        cost = area * thickness_um * 1e-6 * self.coating.density_kg_m3 * price
        return thickness_um, cost

    def summary_lines(self):
        r = self.result
        if not r:
            return []
        return [
            f"Coating: {r['coating']}",
            f"Thickness: {r['thickness_um']:g} um ({r['thickness_mm']:g} mm)",
            f"Surface area: {r['area_m2']:g} m2",
            f"Coating volume: {r['volume_cm3']:.4g} cm3",
            f"Material required: {r['mass_kg']:.4g} kg",
            f"Range check: {r['range_message']}",
        ]
