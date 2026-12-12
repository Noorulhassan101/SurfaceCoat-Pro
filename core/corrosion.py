"""
Corrosion rate by the weight-loss method (ASTM G1 / G31 form).

    W  = Wi - Wf                       weight loss (g)
    CR = (K x W) / (A x T x D)         corrosion rate (mm/year)

with  A in cm2, T in hours, D in g/cm3 and K = 8.76 x 10^4.

Where K comes from (unit check):
    W / (A x D)  gives a thickness loss in cm  -> x 10 for mm
    / T in hours -> x 8760 hours per year
    10 x 8760 = 87 600
"""

from core.base import Analyzer, InputError, require_number

K_MM_PER_YEAR = 87600.0  # for g, cm2, hours, g/cm3


class CorrosionAnalyzer(Analyzer):
    title = "Corrosion Rate (Weight-Loss Method)"

    def __init__(self, initial_weight_g, final_weight_g, area_cm2,
                 time_hours, density_g_cm3):
        super().__init__()
        self.initial_weight_g = initial_weight_g
        self.final_weight_g = final_weight_g
        self.area_cm2 = area_cm2
        self.time_hours = time_hours
        self.density_g_cm3 = density_g_cm3

    def calculate(self):
        wi = require_number(self.initial_weight_g, "Initial weight")
        wf = require_number(self.final_weight_g, "Final weight", allow_zero=True)
        area = require_number(self.area_cm2, "Surface area")
        time = require_number(self.time_hours, "Exposure time")
        density = require_number(self.density_g_cm3, "Material density")

        if wf > wi:
            raise InputError(
                "Final weight cannot be greater than initial weight "
                "(the weight-loss method needs a loss).")

        weight_loss = wi - wf
        rate = (K_MM_PER_YEAR * weight_loss) / (area * time * density)
        return self._store({
            "initial_weight_g": wi,
            "final_weight_g": wf,
            "weight_loss_g": weight_loss,
            "area_cm2": area,
            "time_hours": time,
            "density_g_cm3": density,
            "corrosion_rate_mm_y": rate,
        })

    def summary_lines(self):
        r = self.result
        if not r:
            return []
        return [
            f"Initial weight: {r['initial_weight_g']:g} g",
            f"Final weight: {r['final_weight_g']:g} g",
            f"Weight loss: {r['weight_loss_g']:.4g} g",
            f"Surface area: {r['area_cm2']:g} cm2",
            f"Exposure time: {r['time_hours']:g} h",
            f"Density: {r['density_g_cm3']:g} g/cm3",
            f"Corrosion rate: {r['corrosion_rate_mm_y']:.4g} mm/year",
        ]
