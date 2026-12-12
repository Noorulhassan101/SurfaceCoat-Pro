"""
Coating material cost.

    Volume (m3) = Area (m2) x Thickness (m)
    Mass (kg)   = Volume (m3) x Density (kg/m3)
    Cost (Rs)   = Mass (kg) x Price (Rs/kg)

This is the cost of coating material only. It does not include process,
labour, surface preparation, energy or material wasted during deposition.
"""

from core.base import Analyzer, require_number
from core.thickness import to_micrometres


class CostCalculator(Analyzer):
    title = "Coating Material Cost"

    def __init__(self, area_m2, thickness, thickness_unit, density_g_cm3,
                 price_rs_per_kg):
        super().__init__()
        self.area_m2 = area_m2
        self.thickness = thickness
        self.thickness_unit = thickness_unit
        self.density_g_cm3 = density_g_cm3
        self.price_rs_per_kg = price_rs_per_kg

    def calculate(self):
        area = require_number(self.area_m2, "Surface area")
        thickness = require_number(self.thickness, "Coating thickness")
        density = require_number(self.density_g_cm3, "Material density")
        price = require_number(self.price_rs_per_kg, "Price per kg")

        thickness_m = to_micrometres(thickness, self.thickness_unit) * 1e-6
        volume_m3 = area * thickness_m
        mass_kg = volume_m3 * density * 1000.0   # g/cm3 -> kg/m3
        cost_rs = mass_kg * price
        return self._store({
            "area_m2": area,
            "thickness_m": thickness_m,
            "thickness_um": thickness_m * 1e6,
            "density_g_cm3": density,
            "price_rs_per_kg": price,
            "volume_m3": volume_m3,
            "mass_kg": mass_kg,
            "cost_rs": cost_rs,
        })

    def summary_lines(self):
        r = self.result
        if not r:
            return []
        return [
            f"Surface area: {r['area_m2']:g} m2",
            f"Coating thickness: {r['thickness_um']:g} um",
            f"Density: {r['density_g_cm3']:g} g/cm3",
            f"Price: Rs {r['price_rs_per_kg']:,.2f} per kg",
            f"Coating volume: {r['volume_m3']:.4g} m3",
            f"Material required: {r['mass_kg']:.4g} kg",
            f"Estimated material cost: Rs {r['cost_rs']:,.2f}",
        ]
