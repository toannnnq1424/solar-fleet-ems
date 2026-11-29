"""Built-in integration composition. Vendor names and transport dialects belong here."""

import hashlib

from pydantic import ValidationError

from ..device_information import reported_name_text
from ..domain import SafetyError
from ..equipment_relationships import RelationshipObservation
from ..integration import (
    DeviceObservation,
    DeviceReport,
    IntegrationPlugin,
    IntegrationRegistry,
    MeasurementObservation,
    PlantObservation,
)
from ..providers import provider
from .dessmonitor import Dessmonitor
from .deye import CONTRACTS, Deye, source_time
from .deye_control import compile_deye
from .goodwe import GoodWe
from .goodwe_control import compile_goodwe
from .growatt import Growatt
from .huawei import Huawei
from .solarman import Solarman
from .solis import Solis
from .sungrow import Sungrow
from .sve import SVE


def plant(raw):
    id = raw.get("id")
    if type(id) not in (str, int) or not str(id).strip():
        raise SafetyError("station_identity_invalid")
    return PlantObservation(id, str(raw.get("name") or id), raw.get("regionTimezone"))


def deye_plant(raw):
    base = plant(raw)
    address = raw.get("locationAddress")
    latitude, longitude = raw.get("locationLat"), raw.get("locationLng")
    coordinates = None
    if (
        type(latitude) in (int, float)
        and type(longitude) in (int, float)
        and -85.0511 <= latitude <= 85.0511
        and -180 <= longitude <= 180
        and (latitude, longitude) != (0, 0)
    ):
        coordinates = (float(latitude), float(longitude))
    status = raw.get("connectionStatus")
    connection_state = {
        "NORMAL": "ONLINE", "ALL_OFFLINE": "OFFLINE",
        "PARTIAL_OFFLINE": "PARTIAL_OFFLINE", "NO_DEVICE": "INCOMPLETE",
    }.get(status) if isinstance(status, str) else None
    capacity = raw.get("installedCapacity")
    return PlantObservation(
        base.external_id, base.name, base.timezone,
        address.strip() if isinstance(address, str) and 0 < len(address.strip()) <= 300 else None,
        coordinates=coordinates, connection_state=connection_state,
        pv_capacity_kwp=capacity if type(capacity) in (int, float) and 0 <= capacity <= 1e9 else None,
    )


def device_decoder(online_states, *, preserve_unknown=False, offline_states=None, inventory_clock_types=()):
    def decode(raw):
        serial = raw.get("deviceSn")
        if not isinstance(serial, str) or not serial.strip():
            raise SafetyError("device_identity_invalid")
        try:
            relation=RelationshipObservation.model_validate(raw['reportedRelationship']) if raw.get('reportedRelationship') is not None else None
        except (ValidationError,ValueError,TypeError):
            raise SafetyError('vendor_relationship_invalid') from None
        name = raw.get("reportedName")
        return DeviceObservation(
            serial,
            str(raw.get("deviceType") or "UNKNOWN"),
            raw.get("model"),
            None if preserve_unknown and (raw.get("connectStatus") is None or offline_states is not None
                                         and raw.get("connectStatus") not in (*online_states, *offline_states)) else
            type(raw.get("connectStatus")) is int and raw["connectStatus"] in online_states,
            source_time(raw.get("collectionTime")),
            raw.get("productId"),
            relation,
            reported_name=name if reported_name_text(name) else None,
            configuration_on_parent=raw.get("configurationOnParent") is True,
            inventory_clock_reported=raw.get("deviceType") in inventory_clock_types,
        )

    return decode


def measurement_decoder(online_states, *, preserve_unknown=False, offline_states=None, endpoint_clocks=()):
    def decode(raw):
        points, serial = raw.get("dataList"), raw.get("deviceSn")
        if not isinstance(serial, str) or not serial:
            raise SafetyError("device_identity_invalid")
        if not isinstance(points, list) or any(not isinstance(p, dict) for p in points):
            raise SafetyError("vendor_invalid_measurements")
        point_timestamps = None
        if endpoint_clocks:
            metadata = raw.get("nativeMetadata")
            sources = metadata.get("sources") if isinstance(metadata, dict) else None
            if isinstance(sources, dict):
                clocks = {
                    name: source_time(sources[name].get("collectionTime"))
                    for name in endpoint_clocks if isinstance(sources.get(name), dict)
                }
                point_timestamps = {
                    key: clocks.get(key.partition(".")[0])
                    for point in points if isinstance(key := point.get("key"), str)
                }
        return MeasurementObservation(
            serial,
            None if preserve_unknown and (raw.get("deviceState") is None or offline_states is not None
                                         and raw.get("deviceState") not in (*online_states, *offline_states)) else
            type(raw.get("deviceState")) is int and raw["deviceState"] in online_states,
            source_time(raw.get("collectionTime")),
            points,
            DeviceReport.model_validate(raw["reported"]) if raw.get("reported") is not None else None,
            point_timestamps=point_timestamps,
        )

    return decode


GROUPS = (
    ("basic", "Cơ bản", "Basic", ("SET_WORK_MODE",)),
    (
        "battery",
        "Pin / BMS",
        "Battery / BMS",
        ("SET_RESERVE_SOC", "SET_MAX_CHARGE_CURRENT", "SET_MAX_DISCHARGE_CURRENT"),
    ),
    ("tou", "Lịch / TOU", "Schedule / TOU", ("SET_TOU", "ENABLE_TOU", "DISABLE_TOU")),
    ("meter", "Meter / CT", "Meter / CT", ()),
    ("export", "Phát lưới", "Export", ("SET_ZERO_EXPORT", "SET_EXPORT_LIMIT")),
    ("generator", "Máy phát", "Generator", ()),
    ("grid", "Lưới điện", "Grid", ("ENABLE_GRID_CHARGE", "DISABLE_GRID_CHARGE")),
    ("advanced", "Nâng cao", "Advanced", ()),
    ("native", "Theo hãng / OEM", "Vendor / OEM native", ()),
)


def research_catalog():
    return [
        dict(
            row,
            enabled=False,
            reason=(
                "Endpoint chưa có profile phần cứng và readback đã nghiệm thu."
                if row["mode"] == "CONTROL"
                else "Đọc qua adapter có xác thực."
            ),
        )
        for row in CONTRACTS.values()
    ]


def credential_contract(spec, *, organization=False, brands=()):
    def prepare(values, options):
        if options["region"] not in spec["regions"]:
            raise SafetyError("unsupported_data_center")
        if set(values) != set(spec["fields"]) or any(not v or len(v) > 4096 for v in values.values()):
            raise SafetyError("credentials_incomplete")
        if options.get("org_id") is not None and not organization:
            raise SafetyError("organization_not_supported_for_connector")
        if options.get("equipment_brand") and options["equipment_brand"] not in brands:
            raise SafetyError("equipment_brand_transport_mismatch")
        credentials = dict(values)
        if spec["identity"]:
            credentials["password_sha256"] = hashlib.sha256(credentials.pop("password").encode()).hexdigest()
            credentials["identity_field"] = options["identity_field"]
        if organization:
            credentials["org_id"] = options.get("org_id")
        return credentials

    return prepare


# Advertised features must match the shared controller contract.
_VENDOR_CONFIG = (
    {
        "id": "SVE",
        "factory": SVE,
        "endpoint_clocks": ("InverterDetail", "InverterDetailInfoNewone", "getHybridFlowgraph"),
        "states": (1,),
        "offline_states": (0,),
        "auth": "PASSWORD",
        "features": {"discovery", "latest", "configuration"},
        "compile_intent": None,
        "control_implementation": "not_implemented",
        "documentation": (
            {"kind": "user_manual", "title": "SVE", "label": {"vi": "Tài liệu SVE", "en": "SVE documentation"},
             "url": "https://sve.vn/tai-lieu/", "source_id": "SVE_HBSVE6K_DOCUMENTS_20261111"},
        ),
    },
    {
        "id": "Eybond / SmartESS",
        "factory": Dessmonitor,
        "states": (),
        "offline_states": (),
        "auth": "SIGNED_SESSION",
        "features": {"discovery", "latest"},
        "namespace": "eybond",
        "brands": ("Bluesun",),
        "compile_intent": None,
    },
    {
        "id": "Deye",
        "factory": Deye,
        "states": (1,),
        "inventory_clock_types": ("COLLECTOR",),
        "auth": "TOKEN",
        "features": {"discovery", "latest", "history", "configuration", "alarms", "station_report"},
        "compile_intent": compile_deye,
    },
    {
        "id": "Solis",
        "factory": Solis,
        "states": (1,),
        "auth": "API_KEY",
        "features": {"discovery", "latest"},
        "compile_intent": None,
    },
    {
        "id": "SOLARMAN",
        "factory": Solarman,
        "states": (1, 2),
        "auth": "TOKEN",
        "features": {"discovery", "latest"},
        "compile_intent": None,  # Transport-only; OEM identification required
    },
    {
        "id": "GoodWe",
        "factory": GoodWe,
        "states": (1,),
        "auth": "TOKEN",
        "features": {"discovery", "latest"},
        "compile_intent": compile_goodwe,
        "control_implementation": "partial",
        "documentation": ({
            "kind": "user_manual",
            "title": "SEMS+",
            "label": {"vi": "Hướng dẫn sử dụng SEMS+", "en": "SEMS+ user manual"},
            "url": "https://semsplus.goodwe.com/#/user_manual/pages%2F0002-SM00001-000136-000001.md",
            "platform": "sems_plus",
            "source_id": "GOODWE_SEMSPLUS_USER_MANUAL_20261111",
        }, {
            "kind": "user_manual",
            "title": "GoodWe SEC3000C",
            "label": {"vi": "Hướng dẫn SEC3000C", "en": "SEC3000C user manual"},
            "url": "https://emea.goodwe.com/Ftp/EN/Downloads/User%20Manual/GW_SEC3000C_User-Manual-EN.pdf",
            "device_type": "DATA_LOGGER",
            "model": "SEC3000C",
            "source_id": "GOODWE_SEC3000C_MANUAL_20261128",
        }, {
            "kind": "protocol",
            "title": "GoodWe SEC3000C Modbus v06",
            "label": {"vi": "Tài liệu Modbus SEC3000C v06", "en": "SEC3000C Modbus v06 specification"},
            "url": "https://br.goodwe.com/Ftp/EN/Downloads/GW_SEC3000C_MODBUS-Interface-Definition-Description-EN.pdf",
            "device_type": "DATA_LOGGER",
            "model": "SEC3000C",
            "source_id": "GOODWE_SEC3000C_MODBUS_V06",
        }),
    },
    {
        "id": "Sungrow",
        "factory": Sungrow,
        "states": (1,),
        "auth": "TOKEN",
        "features": {"discovery", "latest"},
        "compile_intent": None,
    },
    {
        "id": "Huawei",
        "factory": Huawei,
        "states": (1,),
        "auth": "TOKEN",
        "features": {"discovery", "latest"},
        "compile_intent": None,  # No accepted cloud or local write mapping is packaged.
    },
    {
        "id": "Growatt",
        "factory": Growatt,
        "states": (1,),
        "auth": "TOKEN",
        "features": {"discovery", "latest"},
        "compile_intent": None,
    },
)


def builtins() -> IntegrationRegistry:
    registry = IntegrationRegistry()
    for cfg in _VENDOR_CONFIG:
        id = cfg["id"]
        factory = cfg["factory"]
        spec = provider(id)
        preserve_unknown = id in ("GoodWe", "SVE", "Eybond / SmartESS")
        groups = tuple(
            {
                "id": key,
                "label": {"vi": vi, "en": en},
                "intents": list(intents),
                "state": "UNKNOWN",
                "native_fields": [],
                "reason": "model_firmware_protocol_acceptance_required",
            }
            for key, vi, en, intents in GROUPS
        )
        plugin_kwargs = {}
        if cfg.get("compile_intent") is not None:
            plugin_kwargs["compile_intent"] = cfg["compile_intent"]
        registry.register(
            IntegrationPlugin(
                id=id,
                version=factory.version,
                factory=factory,
                plant=deye_plant if id == "Deye" else plant,
                device=device_decoder(
                    cfg["states"], preserve_unknown=preserve_unknown, offline_states=cfg.get("offline_states"),
                    inventory_clock_types=cfg.get("inventory_clock_types", ()),
                ),
                measurement=measurement_decoder(
                    cfg["states"], preserve_unknown=preserve_unknown, offline_states=cfg.get("offline_states"),
                    endpoint_clocks=cfg.get("endpoint_clocks", ()),
                ),
                namespace=cfg.get("namespace", id.lower()),
                evidence_ids=tuple(spec["evidence"]),
                authentication=cfg["auth"],
                features=frozenset(cfg["features"]),
                control_implementation=cfg.get("control_implementation", "unverified"),
                native_groups=groups,
                registration=dict(
                    spec,
                    organization=id == "SOLARMAN",
                    equipment_brands=list(cfg.get("brands", ("Bluesun",) if id == "SOLARMAN" else ())),
                ),
                prepare_credentials=credential_contract(
                    spec,
                    organization=id == "SOLARMAN",
                    brands=cfg.get("brands", ("Bluesun",) if id == "SOLARMAN" else ()),
                ),
                documentation=tuple(cfg.get("documentation", ())) + (
                    {"kind": "connection", "title": id, "url": spec["url"]},),
                **plugin_kwargs,
            )
        )
    return registry
