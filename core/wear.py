"""
Wear volume by the Archard wear equation.

    V = (Kw x F x L) / H

    V  wear volume (m3)
    Kw dimensionless wear coefficient
    F  applied normal load (N)
    L  sliding distance (m)
    H  hardness of the softer (wearing) surface (Pa)

Hardness is usually given as Vickers hardness (HV, in kgf/mm2).
Conversion: 1 HV = 9.80665 N/mm2 = 9.80665 x 10^6 Pa.
"""

from core.base import Analyzer, InputError, require_number

PA_PER_HV = 9.80665e6
PA_PER_GPA = 1e9
HARDNESS_UNITS = ("HV", "GPa")


def hardness_to_pa(value, unit):
    if unit == "HV":
        return value * PA_PER_HV
    if unit == "GPa":
        return value * PA_PER_GPA
    raise InputError(f"Unknown hardness unit: {unit}")


class WearAnalyzer(Analyzer):
    title = "Wear Volume (Archard Equation)"

    def __init__(self, wear_coefficient, load_n, distance_m, hardness,
                 hardness_unit="HV"):
        super().__init__()
        self.wear_coefficient = wear_coefficient
        self.load_n = load_n
        self.distance_m = distance_m
        self.hardness = hardness
        self.hardness_unit = hardness_unit

    def calculate(self):
        k = require_number(self.wear_coefficient, "Wear coefficient")
        if k >= 1:
            raise InputError("Wear coefficient must be less than 1 (typically 1e-8 to 1e-2).")
        load = require_number(self.load_n, "Applied load")
        distance = require_number(self.distance_m, "Sliding distance")
        hardness = require_number(self.hardness, "Hardness")
        hardness_pa = hardness_to_pa(hardness, self.hardness_unit)

        volume_m3 = (k * load * distance) / hardness_pa
        return self._store({
            "wear_coefficient": k,
            "load_n": load,
            "distance_m": distance,
            "hardness": hardness,
            "hardness_unit": self.hardness_unit,
            "hardness_pa": hardness_pa,
            "wear_volume_m3": volume_m3,
            "wear_volume_mm3": volume_m3 * 1e9,
        })

    @staticmethod
    def coefficient_from_measurement(volume_mm3, load_n, distance_m,
                                     hardness, hardness_unit="HV"):
        """
        Back-calculate Kw from a measured wear volume (user experiment):
        Kw = V x H / (F x L).
        """
        volume = require_number(volume_mm3, "Measured wear volume") * 1e-9
        load = require_number(load_n, "Applied load")
        distance = require_number(distance_m, "Sliding distance")
        hardness_pa = hardness_to_pa(require_number(hardness, "Hardness"), hardness_unit)
        return volume * hardness_pa / (load * distance)

    def summary_lines(self):
        r = self.result
        if not r:
            return []
        return [
            f"Wear coefficient Kw: {r['wear_coefficient']:.3g}",
            f"Applied load: {r['load_n']:g} N",
            f"Sliding distance: {r['distance_m']:g} m",
            f"Hardness: {r['hardness']:g} {r['hardness_unit']} ({r['hardness_pa']:.3g} Pa)",
            f"Wear volume: {r['wear_volume_mm3']:.4g} mm3 ({r['wear_volume_m3']:.3g} m3)",
        ]
