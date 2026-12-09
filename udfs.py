"""UDFs for the mews weight log: parse a scale reading and band a weight against the bird's target."""

import re

import pixeltable as pxt

GRAMS_PER_UNIT = {'g': 1.0, 'oz': 28.3495, 'lb': 453.592}
_READING = re.compile(r'^\s*(\d+(?:\.\d+)?)\s*(g|oz|lb)\s*$', re.IGNORECASE)


@pxt.udf
def parse_weight_g(raw: str) -> float:
    """'712 g', '25.1 oz' or '1.57 lb' -> grams. A garbled reading raises, so the cell keeps the error."""
    m = _READING.match(raw)
    if m is None:
        raise ValueError(f'unreadable scale reading: {raw!r}')
    return round(float(m.group(1)) * GRAMS_PER_UNIT[m.group(2).lower()], 1)


@pxt.udf
def condition_band(pct_of_target: float) -> str:
    """Falconry flying-weight bands: below 95% is 'sharp' (too light), above 105% is 'high' (too heavy to fly keenly)."""
    if pct_of_target < 95.0:
        return 'sharp'
    if pct_of_target > 105.0:
        return 'high'
    return 'flying weight'
