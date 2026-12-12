"""
Material classes: ``CoatingMaterial`` and ``Substrate``.

Every property is stored as a ``PropertyValue``, which keeps the number
together with its unit, its data label and its source.  This is how the
software follows the rule "clearly label illustrative, published and
experimental data" everywhere, including in the PDF report.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from core.base import require_number

# Data labels used across the application.
PUBLISHED = "published"        # from a handbook, standard or datasheet
ILLUSTRATIVE = "illustrative"  # typical value for demonstration only
ESTIMATED = "estimated"        # estimated market price
EXPERIMENTAL = "experimental"  # measured / entered by the user
USER = "user"                  # value edited by the user (e.g. own price)

DATA_TYPES = (PUBLISHED, ILLUSTRATIVE, ESTIMATED, EXPERIMENTAL, USER)


@dataclass(frozen=True)
class PropertyValue:
    """A number with its unit, data label, source and test conditions."""

    value: float
    unit: str
    data_type: str = ILLUSTRATIVE
    source: str = ""
    conditions: str = ""

    def __post_init__(self):
        if self.data_type not in DATA_TYPES:
            raise ValueError(f"Unknown data type: {self.data_type}")

    def __str__(self):
        return f"{self.value:g} {self.unit} ({self.data_type})"


class Material(ABC):
    """
    Abstract base for anything with a density and a hardness.

    Attributes are kept private (leading underscore) and exposed through
    read-only properties (encapsulation).
    """

    def __init__(self, name, density, hardness=None):
        if not name:
            raise ValueError("Material name is required.")
        self._name = name
        self._density = density      # PropertyValue in g/cm3
        self._hardness = hardness    # PropertyValue in HV, or None

    @property
    def name(self):
        return self._name

    @property
    def density(self):
        """Density as a PropertyValue (g/cm3)."""
        return self._density

    @property
    def density_kg_m3(self):
        """Density converted to SI units (1 g/cm3 = 1000 kg/m3)."""
        return self._density.value * 1000.0

    @property
    def hardness(self):
        """Hardness as a PropertyValue (HV), or None if not available."""
        return self._hardness

    @abstractmethod
    def kind(self):
        """Short description of the material type (polymorphic)."""

    def __repr__(self):
        return f"{type(self).__name__}({self._name!r})"


class Substrate(Material):
    """The base material that receives the coating (e.g. Steel, Aluminum)."""

    def __init__(self, name, density, hardness=None, description=""):
        super().__init__(name, density, hardness)
        self._description = description

    @property
    def description(self):
        return self._description

    def kind(self):
        return "Substrate"


class CoatingMaterial(Material):
    """A coating with its properties, data labels and typical thickness."""

    CATEGORIES = ("Metallic", "Alloy", "Ceramic")

    def __init__(self, name, category, density, hardness=None, *,
                 applications="", price=None, wear_coefficient=None,
                 thickness_ranges=None, corrosion_rates=None,
                 substrates=(), environments=(), notes=""):
        super().__init__(name, density, hardness)
        if category not in self.CATEGORIES:
            raise ValueError(f"Unknown category: {category}")
        self._category = category
        self._applications = applications
        self._price = price                          # PropertyValue Rs/kg
        self._wear_coefficient = wear_coefficient    # PropertyValue, dimensionless
        # list of ThicknessRange objects, one per deposition process
        self._thickness_ranges = list(thickness_ranges or [])
        # {environment: PropertyValue in mm/year}
        self._corrosion_rates = dict(corrosion_rates or {})
        self._substrates = tuple(substrates)
        self._environments = tuple(environments)
        self._notes = notes

    # --- read-only properties -------------------------------------------
    @property
    def category(self):
        return self._category

    @property
    def applications(self):
        return self._applications

    @property
    def price(self):
        return self._price

    @property
    def wear_coefficient(self):
        return self._wear_coefficient

    @property
    def thickness_ranges(self):
        """List of ThicknessRange objects (one per deposition process)."""
        return list(self._thickness_ranges)

    @property
    def substrates(self):
        return self._substrates

    @property
    def environments(self):
        return self._environments

    @property
    def notes(self):
        return self._notes

    # --- behaviour ---------------------------------------------------------
    def kind(self):
        return f"{self._category} coating"

    def corrosion_rate(self, environment):
        """Corrosion rate (PropertyValue, mm/year) for an environment, or None."""
        return self._corrosion_rates.get(environment)

    def is_suitable_for(self, substrate_name=None, environment=None):
        """True if the coating is listed for this substrate and environment."""
        if substrate_name and substrate_name not in self._substrates:
            return False
        if environment and environment not in self._environments:
            return False
        return True

    def set_price(self, price_rs_per_kg):
        """Replace the default estimated price with the user's own price."""
        value = require_number(price_rs_per_kg, "Price per kg")
        self._price = PropertyValue(value, "Rs/kg", USER, "Entered by user")


@dataclass(frozen=True)
class ThicknessRange:
    """Typical thickness range of a coating for one deposition process."""

    process: str
    min_um: float
    max_um: float
    data_type: str = ILLUSTRATIVE
    source: str = ""

    def contains(self, thickness_um):
        return self.min_um <= thickness_um <= self.max_um

    def __str__(self):
        return f"{self.process}: {self.min_um:g}-{self.max_um:g} um ({self.data_type})"
