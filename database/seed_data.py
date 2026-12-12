"""
Initial data loaded into the SQLite database on first run.

Every value carries a data label:
  published    - taken from a named handbook or standard
  illustrative - a typical value for demonstration only; NOT a measured result
  estimated    - rough market price (raw coating material only)

Illustrative values should be replaced with cited values (or the user's own
measurements) before the results are used for real engineering decisions.
"""

CRC = "CRC Handbook of Chemistry and Physics (bulk density at room temperature)"
ISO_9223 = ("ISO 9223:2012, first-year corrosion rate of zinc for the "
            "corrosivity category; midpoint of the published range")
ISO_2081 = "ISO 2081: electroplated zinc on iron/steel, classes Fe/Zn5 to Fe/Zn25"
TYPICAL = "Typical value for demonstration (replace with a cited reference)"
PRICE = "Rough estimate of raw material price, Dec 2026 (edit to current price)"
WEAR_TEST = "Dry sliding against steel, pin-on-disc type test (illustrative)"

ENVIRONMENTS = ("Atmospheric", "Marine", "Industrial")
APPLICATIONS = ("Corrosion Protection", "Wear Resistance", "General Protection")

# Mapping used for the published zinc data (an assumption, shown in the report):
#   Atmospheric -> ISO 9223 category C3 (urban / mild coastal): 0.7-2.1 um/year
#   Industrial  -> C4 (industrial / coastal):                   2.1-4.2 um/year
#   Marine      -> C5 (marine / very high):                     4.2-8.4 um/year
ZINC_CONDITIONS = {
    "Atmospheric": "ISO 9223 category C3, 0.7-2.1 um/year",
    "Industrial": "ISO 9223 category C4, 2.1-4.2 um/year",
    "Marine": "ISO 9223 category C5, 4.2-8.4 um/year",
}

SUBSTRATES = [
    {"name": "Steel", "density": 7.85, "density_type": "published",
     "density_source": "Typical carbon steel value (engineering handbooks)",
     "hardness": 150, "hardness_type": "illustrative", "hardness_source": TYPICAL,
     "description": "Carbon steel: strong and low cost but rusts without protection."},
    {"name": "Aluminum", "density": 2.70, "density_type": "published",
     "density_source": CRC,
     "hardness": 40, "hardness_type": "illustrative", "hardness_source": TYPICAL,
     "description": "Light and naturally corrosion resistant, but soft; coatings add wear resistance."},
]


def _p(value, unit, data_type, source, conditions=""):
    """Shorthand for one labelled property value."""
    return {"value": value, "unit": unit, "data_type": data_type,
            "source": source, "conditions": conditions}


def _illus(value, unit, conditions=""):
    return _p(value, unit, "illustrative", TYPICAL, conditions)


def _corrosion_illus(atmospheric=None, marine=None, industrial=None):
    rates = {"Atmospheric": atmospheric, "Marine": marine, "Industrial": industrial}
    return {env: _illus(rate, "mm/year", f"{env} exposure (illustrative)")
            for env, rate in rates.items() if rate is not None}


ALL_ENV = list(ENVIRONMENTS)
BOTH_SUBSTRATES = ["Steel", "Aluminum"]

COATINGS = [
    {
        "name": "Zinc", "category": "Metallic",
        "applications": "Sacrificial corrosion protection of steel (galvanizing, electroplating)",
        "substrates": ["Steel"], "environments": ALL_ENV,
        "density": _p(7.14, "g/cm3", "published", CRC),
        "hardness": _illus(70, "HV"),
        "price": _p(950, "Rs/kg", "estimated", PRICE),
        "wear_coefficient": _illus(5e-4, "-", WEAR_TEST),
        "corrosion": {env: _p(rate, "mm/year", "published", ISO_9223, ZINC_CONDITIONS[env])
                      for env, rate in (("Atmospheric", 0.0014),
                                        ("Industrial", 0.00315),
                                        ("Marine", 0.0063))},
        "thickness": [("Electroplating", 5, 25, "published", ISO_2081),
                      ("Hot-dip galvanizing", 45, 200, "illustrative", TYPICAL)],
        "notes": "Zinc corrodes in place of steel; a lower rate means a longer coating life.",
    },
    {
        "name": "Nickel", "category": "Metallic",
        "applications": "Decorative and engineering plating, undercoat for chromium",
        "substrates": BOTH_SUBSTRATES, "environments": ["Atmospheric", "Industrial"],
        "density": _p(8.90, "g/cm3", "published", CRC),
        "hardness": _illus(200, "HV"),
        "price": _p(4800, "Rs/kg", "estimated", PRICE),
        "wear_coefficient": _illus(2e-4, "-", WEAR_TEST),
        "corrosion": _corrosion_illus(atmospheric=0.0005, industrial=0.003),
        "thickness": [("Electroplating", 5, 50, "illustrative", TYPICAL)],
        "notes": "Barrier coating: pores or scratches expose the substrate.",
    },
    {
        "name": "Chromium", "category": "Metallic",
        "applications": "Hard chromium for wear surfaces (rods, rolls, moulds)",
        "substrates": BOTH_SUBSTRATES, "environments": ALL_ENV,
        "density": _p(7.15, "g/cm3", "published", CRC),
        "hardness": _illus(900, "HV"),
        "price": _p(3200, "Rs/kg", "estimated", PRICE),
        "wear_coefficient": _illus(5e-5, "-", WEAR_TEST),
        "corrosion": _corrosion_illus(0.0001, 0.0003, 0.0004),
        "thickness": [("Hard chromium plating", 10, 500, "illustrative", TYPICAL)],
        "notes": "Hard chromium plating uses hexavalent chromium baths, which are restricted in many countries.",
    },
    {
        "name": "Zinc-Nickel", "category": "Alloy",
        "applications": "High-performance sacrificial coating for automotive and fasteners",
        "substrates": ["Steel"], "environments": ALL_ENV,
        "density": _p(7.33, "g/cm3", "illustrative",
                      "Calculated by rule of mixtures for Zn-13%Ni (illustrative)"),
        "hardness": _illus(300, "HV"),
        "price": _p(1500, "Rs/kg", "estimated", PRICE),
        "wear_coefficient": _illus(3e-4, "-", WEAR_TEST),
        "corrosion": _corrosion_illus(0.0004, 0.0015, 0.0010),
        "thickness": [("Electroplating", 5, 15, "illustrative", TYPICAL)],
        "notes": "Typically 12-15% nickel.",
    },
    {
        "name": "Ni-Cr", "category": "Alloy",
        "applications": "Thermal-spray coatings for corrosion and high-temperature oxidation",
        "substrates": BOTH_SUBSTRATES, "environments": ALL_ENV,
        "density": _p(8.4, "g/cm3", "illustrative", "Typical value for 80Ni-20Cr alloy (illustrative)"),
        "hardness": _illus(250, "HV"),
        "price": _p(11000, "Rs/kg", "estimated", PRICE),
        "wear_coefficient": _illus(2e-4, "-", WEAR_TEST),
        "corrosion": _corrosion_illus(0.0002, 0.0005, 0.0004),
        "thickness": [("Thermal spray", 100, 500, "illustrative", TYPICAL)],
        "notes": "80Ni-20Cr composition assumed.",
    },
    {
        "name": "Alumina", "category": "Ceramic",
        "applications": "Wear, electrical insulation and chemical resistance (Al2O3)",
        "substrates": BOTH_SUBSTRATES, "environments": ALL_ENV,
        "density": _p(3.99, "g/cm3", "published", CRC),
        "hardness": _illus(1000, "HV", "Plasma-sprayed coating"),
        "price": _p(2800, "Rs/kg", "estimated", PRICE),
        "wear_coefficient": _illus(1e-5, "-", WEAR_TEST),
        "corrosion": {},
        "thickness": [("Plasma spray", 50, 500, "illustrative", TYPICAL)],
        "notes": "No comparable weight-loss corrosion rate (inert barrier coating).",
    },
    {
        "name": "Zirconia", "category": "Ceramic",
        "applications": "Thermal barrier coatings, high-temperature parts (ZrO2)",
        "substrates": BOTH_SUBSTRATES, "environments": ["Atmospheric", "Industrial"],
        "density": _p(5.68, "g/cm3", "published", CRC),
        "hardness": _illus(700, "HV", "Plasma-sprayed coating"),
        "price": _p(14000, "Rs/kg", "estimated", PRICE),
        "wear_coefficient": _illus(2e-5, "-", WEAR_TEST),
        "corrosion": {},
        "thickness": [("Plasma spray", 100, 500, "illustrative", TYPICAL)],
        "notes": "No comparable weight-loss corrosion rate (inert barrier coating).",
    },
    {
        "name": "TiN", "category": "Ceramic",
        "applications": "PVD hard coating for cutting tools and dies (titanium nitride)",
        "substrates": BOTH_SUBSTRATES, "environments": ["Atmospheric", "Industrial"],
        "density": _p(5.21, "g/cm3", "published", CRC),
        "hardness": _illus(2300, "HV"),
        "price": _p(17000, "Rs/kg", "estimated", PRICE),
        "wear_coefficient": _illus(1e-5, "-", WEAR_TEST),
        "corrosion": {},
        "thickness": [("PVD", 1, 5, "illustrative", TYPICAL)],
        "notes": "No comparable weight-loss corrosion rate (thin barrier coating).",
    },
    {
        "name": "CrN", "category": "Ceramic",
        "applications": "PVD hard coating for moulds, machine parts and forming tools (chromium nitride)",
        "substrates": BOTH_SUBSTRATES, "environments": ALL_ENV,
        "density": _p(5.9, "g/cm3", "published", CRC),
        "hardness": _illus(1800, "HV"),
        "price": _p(11000, "Rs/kg", "estimated", PRICE),
        "wear_coefficient": _illus(8e-6, "-", WEAR_TEST),
        "corrosion": {},
        "thickness": [("PVD", 1, 10, "illustrative", TYPICAL)],
        "notes": "No comparable weight-loss corrosion rate (thin barrier coating).",
    },
    {
        "name": "WC-Co", "category": "Ceramic",
        "applications": "HVOF cermet coating for severe abrasion and erosion (tungsten carbide-cobalt)",
        "substrates": BOTH_SUBSTRATES, "environments": ["Atmospheric", "Industrial"],
        "density": _p(14.3, "g/cm3", "illustrative", "Typical value for WC-12Co (illustrative)"),
        "hardness": _illus(1200, "HV", "HVOF coating"),
        "price": _p(17000, "Rs/kg", "estimated", PRICE),
        "wear_coefficient": _illus(5e-6, "-", WEAR_TEST),
        "corrosion": {},
        "thickness": [("HVOF spray", 50, 500, "illustrative", TYPICAL)],
        "notes": "Cermet (ceramic particles in a cobalt binder), grouped with ceramics. "
                 "No comparable weight-loss corrosion rate.",
    },
]
