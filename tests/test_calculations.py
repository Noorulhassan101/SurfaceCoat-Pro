"""
Tests for the calculations, the database and the optimization engine.

Run from the project folder:   python -m pytest
"""

import math

import pytest

from core.base import InputError
from core.corrosion import CorrosionAnalyzer, K_MM_PER_YEAR
from core.cost import CostCalculator
from core.material import (EXPERIMENTAL, ILLUSTRATIVE, PUBLISHED, CoatingMaterial,
                           PropertyValue, ThicknessRange)
from core.optimization import (APPLICATION_WEIGHTS, OptimizationEngine,
                               normalize_lower_is_better)
from core.thickness import ThicknessAnalyzer, to_micrometres
from core.wear import PA_PER_HV, WearAnalyzer
from database.database import Database


# --- helpers ---------------------------------------------------------------------
def coating(name="Test", density=7.0, hardness=500, price=1000.0, k=1e-4,
            rate=0.001, label=PUBLISHED, ranges=((1, 100),), envs=("Marine",),
            substrates=("Steel",)):
    return CoatingMaterial(
        name, "Metallic",
        PropertyValue(density, "g/cm3", label),
        PropertyValue(hardness, "HV", label) if hardness else None,
        price=PropertyValue(price, "Rs/kg", "estimated"),
        wear_coefficient=PropertyValue(k, "-", label) if k else None,
        thickness_ranges=[ThicknessRange("Test", lo, hi) for lo, hi in ranges],
        corrosion_rates={"Marine": PropertyValue(rate, "mm/year", label)} if rate else {},
        substrates=substrates, environments=envs)


@pytest.fixture
def db(tmp_path):
    database = Database(tmp_path / "test.db")
    yield database
    database.close()


# --- thickness ---------------------------------------------------------------------
def test_unit_conversion():
    assert to_micrometres(1, "mm") == 1000
    assert to_micrometres(25, "um") == 25


def test_thickness_volume_and_mass():
    # 2 m2 x 50 um = 1e-4 m3; x 7000 kg/m3 = 0.7 kg
    r = ThicknessAnalyzer(coating(density=7.0), 0.05, "mm", area_m2=2).calculate()
    assert r["thickness_um"] == pytest.approx(50)
    assert r["volume_m3"] == pytest.approx(1e-4)
    assert r["mass_kg"] == pytest.approx(0.7)


@pytest.mark.parametrize("value, status", [(1, "ok"), (100, "ok"), (0.5, "outside"), (101, "outside")])
def test_thickness_range_boundaries(value, status):
    assert ThicknessAnalyzer(coating(), value, "um").validate()[0] == status


def test_thickness_no_range_data():
    assert ThicknessAnalyzer(coating(ranges=()), 10).validate()[0] == "no_data"


def test_cost_curve_is_linear():
    t, cost = ThicknessAnalyzer(coating(), 10, area_m2=1).cost_curve(1000, points=5)
    assert t[0] == 1 and t[-1] == 100
    assert cost[-1] / cost[0] == pytest.approx(100)


# --- corrosion ---------------------------------------------------------------------
def test_corrosion_rate_formula():
    # W = 0.1 g, A = 10 cm2, T = 720 h, D = 7.87 g/cm3
    r = CorrosionAnalyzer(10.0, 9.9, 10, 720, 7.87).calculate()
    expected = K_MM_PER_YEAR * 0.1 / (10 * 720 * 7.87)
    assert r["weight_loss_g"] == pytest.approx(0.1)
    assert r["corrosion_rate_mm_y"] == pytest.approx(expected)
    assert r["corrosion_rate_mm_y"] == pytest.approx(0.1546, rel=1e-3)


def test_corrosion_k_constant_unit_check():
    # 10 mm per cm x 8760 hours per year
    assert K_MM_PER_YEAR == 10 * 24 * 365


def test_corrosion_zero_loss_gives_zero_rate():
    assert CorrosionAnalyzer(5, 5, 1, 1, 7).calculate()["corrosion_rate_mm_y"] == 0


@pytest.mark.parametrize("args", [
    (9.0, 10.0, 10, 720, 7.87),   # final weight > initial
    (10.0, 9.9, 0, 720, 7.87),    # zero area
    (10.0, 9.9, 10, -5, 7.87),    # negative time
    (10.0, 9.9, 10, 720, 0),      # zero density
    ("", 9.9, 10, 720, 7.87),     # empty input
    ("abc", 9.9, 10, 720, 7.87),  # text input
    ("nan", 9.9, 10, 720, 7.87),  # not a number
])
def test_corrosion_invalid_inputs(args):
    with pytest.raises(InputError):
        CorrosionAnalyzer(*args).calculate()


def test_overflowing_inputs_are_rejected_not_crashing():
    with pytest.raises(InputError):
        CorrosionAnalyzer(1e308, 0, 1e-300, 1e-10, 1e-10).calculate()
    with pytest.raises(InputError):
        CostCalculator(1e300, 1e300, "mm", 1e300, 1e300).calculate()


def test_extreme_but_valid_inputs():
    # Very small but physical values must still work.
    r = CorrosionAnalyzer(1e-3, 9.99e-4, 1e-2, 1, 7.14).calculate()
    assert r["corrosion_rate_mm_y"] > 0


# --- wear ----------------------------------------------------------------------
def test_archard_wear_volume():
    # V = 1e-4 x 10 N x 1000 m / (500 HV x 9.80665e6 Pa)
    r = WearAnalyzer(1e-4, 10, 1000, 500, "HV").calculate()
    expected = 1e-4 * 10 * 1000 / (500 * PA_PER_HV)
    assert r["wear_volume_m3"] == pytest.approx(expected)
    assert r["wear_volume_mm3"] == pytest.approx(expected * 1e9)


def test_wear_hardness_in_gpa():
    r = WearAnalyzer(1e-4, 10, 1000, 2, "GPa").calculate()
    assert r["hardness_pa"] == 2e9


def test_wear_coefficient_round_trip():
    v = WearAnalyzer(3e-5, 20, 500, 800).calculate()["wear_volume_mm3"]
    assert WearAnalyzer.coefficient_from_measurement(v, 20, 500, 800) == pytest.approx(3e-5)


@pytest.mark.parametrize("args", [(1.5, 10, 1000, 500), (0, 10, 1000, 500),
                                  (1e-4, -1, 1000, 500), (1e-4, 10, 1000, 0)])
def test_wear_invalid_inputs(args):
    with pytest.raises(InputError):
        WearAnalyzer(*args).calculate()


# --- cost ----------------------------------------------------------------------
def test_cost_calculation():
    # 1 m2 x 10 um = 1e-5 m3; x 7140 kg/m3 = 0.0714 kg; x Rs 950 = Rs 67.83
    r = CostCalculator(1, 10, "um", 7.14, 950).calculate()
    assert r["volume_m3"] == pytest.approx(1e-5)
    assert r["mass_kg"] == pytest.approx(0.0714)
    assert r["cost_rs"] == pytest.approx(67.83)


def test_cost_mm_input_matches_um():
    a = CostCalculator(1, 0.01, "mm", 7.14, 950).calculate()["cost_rs"]
    b = CostCalculator(1, 10, "um", 7.14, 950).calculate()["cost_rs"]
    assert a == pytest.approx(b)


@pytest.mark.parametrize("args", [(0, 10, "um", 7, 950), (1, -1, "um", 7, 950),
                                  (1, 10, "um", 7, ""), (1, 10, "cm", 7, 950)])
def test_cost_invalid_inputs(args):
    with pytest.raises(InputError):
        CostCalculator(*args).calculate()


# --- optimization ----------------------------------------------------------------
def test_normalization_best_is_100():
    scores = normalize_lower_is_better([2.0, 4.0, 8.0])
    assert list(scores) == [100, 50, 25]


def test_ranking_order_and_weights():
    cheap = coating("Cheap", price=100, rate=0.004, k=4e-4)
    durable = coating("Durable", price=1000, rate=0.001, k=1e-4)
    engine = OptimizationEngine([cheap, durable], substrate="Steel", environment="Marine",
                                weights={"corrosion": 1, "wear": 0, "cost": 0})
    df = engine.run()
    assert list(df["Coating"]) == ["Durable", "Cheap"]
    assert df.loc[0, "total_score"] == pytest.approx(100)
    assert df.loc[1, "total_score"] == pytest.approx(25)

    df = OptimizationEngine([cheap, durable], substrate="Steel", environment="Marine",
                            weights={"corrosion": 0, "wear": 0, "cost": 5}).run()
    assert df.loc[0, "Coating"] == "Cheap"


def test_weights_are_rescaled():
    engine = OptimizationEngine([], weights={"corrosion": 2, "wear": 1, "cost": 1})
    assert engine.weights == {"corrosion": 0.5, "wear": 0.25, "cost": 0.25}


def test_all_zero_weights_rejected():
    with pytest.raises(InputError):
        OptimizationEngine([], weights={"corrosion": 0, "wear": 0, "cost": 0})


def test_missing_data_is_excluded():
    no_corrosion = coating("NoData", rate=None)
    engine = OptimizationEngine([no_corrosion, coating("Full")], substrate="Steel",
                                environment="Marine")
    df = engine.run()
    assert list(df["Coating"]) == ["Full"]
    assert engine.excluded[0][0] == "NoData"
    assert "corrosion" in engine.excluded[0][1]


def test_missing_data_allowed_when_weight_is_zero():
    engine = OptimizationEngine([coating("NoData", rate=None)], substrate="Steel",
                                environment="Marine",
                                weights={"corrosion": 0, "wear": 1, "cost": 1})
    assert len(engine.run()) == 1


def test_illustrative_data_can_be_excluded():
    illus = coating("Illus", label=ILLUSTRATIVE)
    engine = OptimizationEngine([illus], substrate="Steel", environment="Marine",
                                include_illustrative=False)
    assert engine.run().empty
    engine = OptimizationEngine([illus], substrate="Steel", environment="Marine")
    engine.run()
    assert engine.uses_illustrative_data
    assert "demonstration only" in engine.explanation()


def test_substrate_and_environment_filter():
    engine = OptimizationEngine([coating(substrates=("Steel",), envs=("Marine",))],
                                substrate="Aluminum", environment="Marine")
    assert engine.run().empty and "Aluminum" in engine.excluded[0][1]


def test_experimental_data_preferred():
    c = coating("C", rate=0.01, label=ILLUSTRATIVE)
    user = {"C": {"corrosion": PropertyValue(0.002, "mm/year", EXPERIMENTAL, conditions="Marine")}}
    df = OptimizationEngine([c], substrate="Steel", environment="Marine",
                            user_data=user).run()
    assert df.loc[0, "corrosion"] == 0.002
    assert df.loc[0, "corrosion_data"] == EXPERIMENTAL


def test_user_corrosion_from_other_environment_ignored():
    c = coating("C", rate=0.01)
    user = {"C": {"corrosion": PropertyValue(0.002, "mm/year", EXPERIMENTAL, conditions="Industrial")}}
    df = OptimizationEngine([c], substrate="Steel", environment="Marine",
                            user_data=user).run()
    assert df.loc[0, "corrosion"] == 0.01


def test_explanation_warns_when_thickness_outside_range():
    engine = OptimizationEngine([coating("Thin", ranges=((1, 5),))], substrate="Steel",
                                environment="Marine", thickness=25)
    engine.run()
    assert "outside the typical thickness range" in engine.explanation()


def test_application_presets_sum_to_one():
    for weights in APPLICATION_WEIGHTS.values():
        assert math.isclose(sum(weights.values()), 1.0)


# --- database ----------------------------------------------------------------------
def test_database_seeds_ten_coatings(db):
    names = [c.name for c in db.load_coatings()]
    assert names == ["Zinc", "Nickel", "Chromium", "Zinc-Nickel", "Ni-Cr",
                     "Alumina", "Zirconia", "TiN", "CrN", "WC-Co"]
    assert [s.name for s in db.load_substrates()] == ["Steel", "Aluminum"]


def test_every_value_has_unit_label_and_source(db):
    df = db.sources_dataframe()
    assert not df.empty
    assert df["Unit"].notna().all() and (df["Unit"] != "").all()
    assert df["Data"].isin([PUBLISHED, ILLUSTRATIVE, "estimated"]).all()
    assert df["Source"].notna().all() and (df["Source"] != "").all()


def test_price_update_is_labelled_user(db):
    db.update_price("Zinc", 1200)
    zinc = next(c for c in db.load_coatings() if c.name == "Zinc")
    assert zinc.price.value == 1200 and zinc.price.data_type == "user"


def test_measurements_round_trip(db):
    db.add_measurement("Nickel", "corrosion", 0.002, environment="Marine",
                       conditions="Salt spray, 500 h")
    db.add_measurement("Nickel", "wear", 1e-4)
    assert len(db.measurements_dataframe()) == 2
    data = db.user_data("Marine")
    assert data["Nickel"]["corrosion"].value == 0.002
    assert data["Nickel"]["wear_coefficient"].data_type == EXPERIMENTAL
    assert "corrosion" not in db.user_data("Industrial").get("Nickel", {})


def test_measurement_validation(db):
    with pytest.raises(InputError):
        db.add_measurement("Nickel", "corrosion", 0.002)          # no environment
    with pytest.raises(InputError):
        db.add_measurement("Unobtainium", "wear", 1e-4)           # unknown coating
    with pytest.raises(InputError):
        db.add_measurement("Nickel", "wear", -1)                  # negative value


def test_full_ranking_on_seed_data(db):
    engine = OptimizationEngine(db.load_coatings(), substrate="Steel",
                                environment="Marine",
                                weights=APPLICATION_WEIGHTS["General Protection"])
    df = engine.run()
    # Only metallic/alloy coatings have comparable corrosion data in Marine.
    assert set(df["Coating"]) == {"Zinc", "Chromium", "Zinc-Nickel", "Ni-Cr"}
    assert df["total_score"].between(0, 100).all()
    excluded = dict(engine.excluded)
    assert "Nickel" in excluded and "Alumina" in excluded


def test_wear_preset_ranks_ceramics(db):
    engine = OptimizationEngine(db.load_coatings(), substrate="Steel",
                                environment="Industrial",
                                weights=APPLICATION_WEIGHTS["Wear Resistance"])
    assert "CrN" in set(engine.run()["Coating"])
