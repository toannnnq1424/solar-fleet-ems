"""Independent decoder of the official unit-bearing SEMS+ price-chart contract.

Official PriceChart caller and Cl request, observed 2026-10-25. No source copy,
currency conversion, held-forward price, forecast, tax or billing calculation.
"""

from ..domain import VendorError
from ..reported_tariffs import TariffReport
from ..vendor_clock import monitoring_instant

TARIFF_CURVE = "/web/sems/sems-plant/api/elec_price/station/statistics"
EVIDENCE = "GOODWE_TARIFF_CURVE_20261025"


def tariff_rows(raw, station_id, day, name, zone):
    from .goodwe_plus import reported_number
    from .goodwe_station_history import series_clocks

    try:
        if (
            not isinstance(raw, dict)
            or not isinstance(raw.get("dataList"), list)
            or len(raw["dataList"]) > 64
        ):
            raise ValueError
        if "stationId" in raw and raw["stationId"] != station_id:
            raise ValueError
        rows, seen, currency = {}, set(), None
        for item in raw["dataList"]:
            if not isinstance(item, dict):
                raise ValueError
            key = item.get("item")
            if key not in ("buy", "sell"):
                continue
            if key in seen or "stationId" in item and item["stationId"] != station_id:
                raise ValueError
            seen.add(key)
            code = item.get("currency")
            if (
                not isinstance(code, str)
                or len(code) != 3
                or not code.isascii()
                or not code.isalpha()
                or code != code.upper()
            ):
                raise ValueError
            if currency is not None and code != currency:
                raise ValueError
            currency = code
            series_clocks(item, day, zone)
            stamps = set()
            for point in item["powerData"]:
                if "stationId" in point and point["stationId"] != station_id:
                    raise ValueError
                stamp = monitoring_instant(point.get("tp"), name)
                if stamp is None or stamp in stamps:
                    raise ValueError
                stamps.add(stamp)
                # Negative dynamic prices and explicit zero are legitimate.
                rows.setdefault(stamp.isoformat(), {})[key] = reported_number(point.get("price"))
        if raw["dataList"] and not seen:
            raise ValueError
        return TariffReport(
            station_id=station_id,
            day=day,
            source_timezone=name,
            currency=currency,
            points=[{"timestamp": stamp, "values": values} for stamp, values in sorted(rows.items())],
            evidence_ids=[EVIDENCE],
        )
    except (ValueError, TypeError, OverflowError, VendorError):
        raise VendorError("vendor_invalid_tariff_curve") from None
