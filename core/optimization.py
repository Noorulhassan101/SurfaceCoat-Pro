"""
Optimization engine: ranks coatings by corrosion resistance, wear resistance
and cost using user-assigned weights.

Method
------
1. Filter coatings that suit the selected substrate and environment.
2. For each criterion with a weight above zero, pick the best available data
   for every coating (experimental > published > illustrative).  A coating
   with missing data for any weighted criterion is excluded, with a reason.
3. Compute the comparison values under identical conditions:
     corrosion: corrosion rate in the selected environment (mm/year)
     wear:      Archard wear volume at the same load and sliding distance
     cost:      material cost at the same surface area and thickness
   For all three, lower is better.
4. Normalize to 0-100 with   score = 100 x (best value / value),
   so the best coating on a criterion scores 100 and the others score in
   proportion to how far they are from it.
5. Total score = sum(weight x score) with weights rescaled to add up to 1.
"""

import numpy as np
import pandas as pd

from core.base import InputError, require_number
from core.material import EXPERIMENTAL, ILLUSTRATIVE, PUBLISHED
from core.thickness import to_micrometres
from core.wear import PA_PER_HV

CRITERIA = ("corrosion", "wear", "cost")

# Default weights (corrosion, wear, cost) set by the Application dropdown.
# "General Protection" uses the 50/30/20 split from the project notes.
# "Wear Resistance" gives corrosion zero weight so that ceramic and PVD
# coatings, which have no comparable weight-loss corrosion rate, can be ranked.
APPLICATION_WEIGHTS = {
    "Corrosion Protection": {"corrosion": 0.6, "wear": 0.2, "cost": 0.2},
    "Wear Resistance": {"corrosion": 0.0, "wear": 0.7, "cost": 0.3},
    "General Protection": {"corrosion": 0.5, "wear": 0.3, "cost": 0.2},
}

# Common reference conditions for the wear comparison.  Because scores are
# ratios, the chosen load and distance do not change the ranking; they only
# set the size of the wear volume shown in the table.
REFERENCE_LOAD_N = 10.0
REFERENCE_DISTANCE_M = 1000.0

# Preference order when more than one value exists.
_DATA_PRIORITY = {EXPERIMENTAL: 0, PUBLISHED: 1, ILLUSTRATIVE: 2}


def _weakest_label(*labels):
    """The least reliable of several data labels (illustrative beats published)."""
    return max(labels, key=lambda label: _DATA_PRIORITY.get(label, 1))


def normalize_lower_is_better(values):
    """Ratio normalization: best (smallest) value -> 100."""
    values = np.asarray(values, dtype=float)
    if values.size == 0:
        return values
    if np.any(values <= 0):
        raise ValueError("Comparison values must be positive.")
    return 100.0 * values.min() / values


class OptimizationEngine:
    def __init__(self, coatings, *, substrate=None, environment=None,
                 weights=None, area_m2=1.0, thickness=25.0, thickness_unit="um",
                 include_illustrative=True, user_data=None):
        """
        coatings:   list of CoatingMaterial
        user_data:  {coating name: {"corrosion": PropertyValue,
                                     "wear_coefficient": PropertyValue}}
                    experimental values entered by the user
        include_illustrative: when False, illustrative values count as missing
        """
        self.coatings = list(coatings)
        self.substrate = substrate
        self.environment = environment
        self.weights = self._clean_weights(weights or APPLICATION_WEIGHTS["General Protection"])
        self.area_m2 = require_number(area_m2, "Surface area")
        self.thickness_um = to_micrometres(require_number(thickness, "Thickness"), thickness_unit)
        self.include_illustrative = include_illustrative
        self.user_data = user_data or {}
        self.ranking = None     # DataFrame after run()
        self.excluded = []      # list of (name, reason)

    @staticmethod
    def _clean_weights(weights):
        cleaned = {}
        for name in CRITERIA:
            cleaned[name] = require_number(weights.get(name, 0), f"{name.title()} weight",
                                           allow_zero=True)
        total = sum(cleaned.values())
        if total <= 0:
            raise InputError("At least one weight must be greater than zero.")
        return {name: value / total for name, value in cleaned.items()}

    # --- data selection ------------------------------------------------------
    def _usable(self, prop):
        if prop is None:
            return False
        return self.include_illustrative or prop.data_type != ILLUSTRATIVE

    def _pick(self, *candidates):
        """Most reliable usable value among several PropertyValues."""
        usable = [c for c in candidates if self._usable(c)]
        if not usable:
            return None
        return min(usable, key=lambda p: _DATA_PRIORITY.get(p.data_type, 1))

    def _corrosion(self, coating):
        user = self.user_data.get(coating.name, {}).get("corrosion")
        if user is not None and getattr(user, "conditions", "") != self.environment:
            user = None  # only comparable if measured in the same environment
        prop = self._pick(user, coating.corrosion_rate(self.environment))
        if prop is None:
            return None, None
        return prop.value, prop.data_type

    def _wear(self, coating):
        user = self.user_data.get(coating.name, {}).get("wear_coefficient")
        k = self._pick(user, coating.wear_coefficient)
        h = coating.hardness if self._usable(coating.hardness) else None
        if k is None or h is None:
            return None, None
        volume_m3 = k.value * REFERENCE_LOAD_N * REFERENCE_DISTANCE_M / (h.value * PA_PER_HV)
        return volume_m3 * 1e9, _weakest_label(k.data_type, h.data_type)

    def _cost(self, coating):
        price, density = coating.price, coating.density
        if price is None or not self._usable(density):
            return None, None
        mass_kg = self.area_m2 * self.thickness_um * 1e-6 * coating.density_kg_m3
        # Prices are labelled "estimated" or "user"; density decides reliability.
        return mass_kg * price.value, density.data_type

    # --- ranking -------------------------------------------------------------
    def run(self):
        rows, self.excluded = [], []
        getters = {"corrosion": self._corrosion, "wear": self._wear, "cost": self._cost}

        for coating in self.coatings:
            if not coating.is_suitable_for(self.substrate, None):
                self.excluded.append((coating.name, f"Not suitable for {self.substrate} substrate"))
                continue
            if not coating.is_suitable_for(None, self.environment):
                self.excluded.append((coating.name, f"Not suitable for {self.environment} environment"))
                continue

            row = {"Coating": coating.name, "Category": coating.category}
            missing = []
            for name in CRITERIA:
                value, label = getters[name](coating)
                row[name], row[f"{name}_data"] = value, label
                if self.weights[name] > 0 and value is None:
                    missing.append(name)
            if missing:
                self.excluded.append((coating.name, "No comparable data for " + ", ".join(missing)))
                continue

            ranges = coating.thickness_ranges
            row["thickness_ok"] = any(r.contains(self.thickness_um) for r in ranges) if ranges else None
            rows.append(row)

        if not rows:
            self.ranking = pd.DataFrame()
            return self.ranking

        df = pd.DataFrame(rows)
        df["total_score"] = 0.0
        for name in CRITERIA:
            if self.weights[name] > 0:
                df[f"{name}_score"] = normalize_lower_is_better(df[name].to_numpy())
                df["total_score"] += self.weights[name] * df[f"{name}_score"]
            else:
                df[f"{name}_score"] = np.nan
        df = df.sort_values("total_score", ascending=False).reset_index(drop=True)
        df.insert(0, "Rank", range(1, len(df) + 1))
        self.ranking = df
        return df

    @property
    def uses_illustrative_data(self):
        if self.ranking is None or self.ranking.empty:
            return False
        labels = [self.ranking[f"{n}_data"] for n in CRITERIA if self.weights[n] > 0]
        return any((col == ILLUSTRATIVE).any() for col in labels)

    def explanation(self):
        """Short text explaining the top-ranked coating."""
        if self.ranking is None:
            raise RuntimeError("Call run() first.")
        if self.ranking.empty:
            return ("No coating could be ranked: none had comparable data for all "
                    "weighted criteria under the selected conditions.")
        best = self.ranking.iloc[0]
        weighted = [n for n in CRITERIA if self.weights[n] > 0]
        strongest = max(weighted, key=lambda n: best[f"{n}_score"])
        words = {"corrosion": "corrosion resistance", "wear": "wear resistance",
                 "cost": "material cost"}
        weights_text = ", ".join(f"{words[n]} {self.weights[n]:.0%}" for n in weighted)
        text = (f"{best['Coating']} ranks first with a weighted score of "
                f"{best['total_score']:.1f}/100 (weights: {weights_text}). "
                f"Its strongest criterion is {words[strongest]} "
                f"({best[f'{strongest}_score']:.0f}/100).")
        if len(self.ranking) > 1:
            second = self.ranking.iloc[1]
            text += f" Next is {second['Coating']} at {second['total_score']:.1f}/100."
        thickness_ok = best.get("thickness_ok")
        if thickness_ok is not None and not pd.isna(thickness_ok) and not bool(thickness_ok):
            text += (f" Note: {self.thickness_um:g} \u00b5m is outside the typical "
                     f"thickness range for {best['Coating']}.")
        if self.uses_illustrative_data:
            text += (" This ranking uses illustrative values and is for "
                     "demonstration only.")
        return text
