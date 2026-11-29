"""First-slot forecast feedback adapted from EMHASS Forecast.get_mix_forecast.

Copyright (c) 2021-2026 David HERNANDEZ TORRES. MIT; see
data/licenses/emhass-MIT.txt. Local source forecast.py SHA256
8cf557d241b7b9f77380a50dd3b1716afcd18d685690a17ca564f34b2406d071.
Changes: pure scalar/sequence input, immutable output, explicit normalized
weight, finite nonnegative values; pandas and runtime dependencies removed.
"""

import math


def mix_first_slot(values, live, forecast_weight, *, ignore_feedback=False):
    output = list(values)
    def valid(value):
        try:
            return type(value) in (int, float) and math.isfinite(value) and value >= 0
        except OverflowError:
            return False
    if (ignore_feedback or not output or not valid(live) or not valid(output[0])
            or not valid(forecast_weight) or forecast_weight > 1):
        return output, False
    output[0] = forecast_weight * output[0] + (1 - forecast_weight) * live
    return output, True
