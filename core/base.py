"""
Shared building blocks for every calculator in SurfaceCoat Pro.

- ``InputError``: raised when a user value is missing, negative or out of range.
  The GUI catches it and shows the message next to the form instead of crashing.
- ``Analyzer``: abstract base class.  Every calculator (thickness, corrosion,
  wear, cost) inherits from it and must implement ``calculate()``.  Because all
  of them share the same interface, the GUI and the report generator can treat
  them the same way (polymorphism).
"""

from abc import ABC, abstractmethod
import math


class InputError(ValueError):
    """A user input is invalid. The message is written for the end user."""


def require_number(value, name, *, positive=True, allow_zero=False):
    """
    Convert ``value`` to float and check it.

    ``value`` may be a number or a string typed in the GUI.  Raises
    ``InputError`` with a readable message if it is not a valid number.
    """
    if value is None or (isinstance(value, str) and value.strip() == ""):
        raise InputError(f"{name} is required.")
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise InputError(f"{name} must be a number.") from None
    if math.isnan(number) or math.isinf(number):
        raise InputError(f"{name} must be a finite number.")
    if positive:
        if allow_zero and number < 0:
            raise InputError(f"{name} cannot be negative.")
        if not allow_zero and number <= 0:
            raise InputError(f"{name} must be greater than zero.")
    return number


class Analyzer(ABC):
    """Abstract base class for all engineering calculators."""

    #: Short name shown in the GUI and in the PDF report.
    title = "Analyzer"

    def __init__(self):
        self._result = None  # filled by calculate(); read through .result

    @property
    def result(self):
        """The dictionary returned by the last successful ``calculate()``."""
        return self._result

    @abstractmethod
    def calculate(self):
        """Run the calculation, store it in ``self._result`` and return it."""

    @abstractmethod
    def summary_lines(self):
        """Human-readable lines describing the last result (for the report)."""

    def _store(self, result):
        """Keep the result, after checking no value overflowed to inf/NaN."""
        for key, value in result.items():
            if isinstance(value, float) and (math.isinf(value) or math.isnan(value)):
                raise InputError("The inputs are too large or too small to give a valid "
                                 f"result ({key.replace('_', ' ')}). Check the magnitudes.")
        self._result = result
        return result
