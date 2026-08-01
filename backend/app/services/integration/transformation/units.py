"""
Clinical and Measurement Unit Conversion Engine.
"""

import logging
from typing import Optional, Union

logger = logging.getLogger(__name__)


class UnitConverter:
    """
    Handles unit conversions for clinical vital signs, body metrics, and lab measurements.
    """

    @classmethod
    def convert(
        cls,
        value: Union[float, int],
        source_unit: str,
        target_unit: str,
        round_digits: Optional[int] = 2,
    ) -> float:
        """
        Convert a numerical value from source unit to target unit.

        :param value: Numeric measurement value.
        :param source_unit: Source unit string (e.g. lbs, in, F, mg_dl).
        :param target_unit: Target unit string (e.g. kg, cm, C, mmol_l).
        :param round_digits: Decimal precision to round result.
        :return: Converted float value.
        """
        if value is None:
            return 0.0

        val = float(value)
        src = source_unit.strip().lower()
        tgt = target_unit.strip().lower()

        if src == tgt:
            return round(val, round_digits) if round_digits is not None else val

        res = val

        # Weight conversions
        if src in ("lbs", "lb", "pounds") and tgt in ("kg", "kilograms"):
            res = val * 0.45359237
        elif src in ("kg", "kilograms") and tgt in ("lbs", "lb", "pounds"):
            res = val / 0.45359237
        elif src in ("g", "grams") and tgt in ("kg", "kilograms"):
            res = val / 1000.0
        elif src in ("kg", "kilograms") and tgt in ("g", "grams"):
            res = val * 1000.0

        # Height/Length conversions
        elif src in ("in", "inches", '"') and tgt in ("cm", "centimeters"):
            res = val * 2.54
        elif src in ("cm", "centimeters") and tgt in ("in", "inches", '"'):
            res = val / 2.54
        elif src in ("m", "meters") and tgt in ("cm", "centimeters"):
            res = val * 100.0
        elif src in ("cm", "centimeters") and tgt in ("m", "meters"):
            res = val / 100.0

        # Temperature conversions
        elif src in ("f", "fahrenheit") and tgt in ("c", "celsius"):
            res = (val - 32.0) * (5.0 / 9.0)
        elif src in ("c", "celsius") and tgt in ("f", "fahrenheit"):
            res = (val * (9.0 / 5.0)) + 32.0

        # Blood Glucose conversions (mg/dL <-> mmol/L)
        elif src in ("mg_dl", "mg/dl") and tgt in ("mmol_l", "mmol/l"):
            res = val / 18.0182
        elif src in ("mmol_l", "mmol/l") and tgt in ("mg_dl", "mg/dl"):
            res = val * 18.0182

        else:
            logger.warning("Unsupported unit conversion from '%s' to '%s'. Returning original value.", source_unit, target_unit)

        return round(res, round_digits) if round_digits is not None else res
