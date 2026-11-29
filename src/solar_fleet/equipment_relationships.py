"""Reported equipment associations, distinct from electrical topology/control."""

import re

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .domain import Device, SafetyError, utcnow


class RelationshipObservation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    parent_serial: str = Field(min_length=1, max_length=200)
    port: str | None = Field(default=None, pattern=r"^[0-9]{1,2}$")
    evidence_ids: list[str] = Field(default_factory=list, max_length=20)


class EquipmentRelationships:
    def __init__(self, controller):
        self.controller, self.store = controller, controller.store

    def context(self, parent_id, child_id):
        from .controller import entity_id

        if not all(isinstance(key, str) and key for key in (parent_id, child_id)):
            return None
        parent, child = (self.store.get("device", key) for key in (parent_id, child_id))
        if not parent or not child or parent_id == child_id:
            return None
        try:
            parent, child = (Device.model_validate(row).model_dump(mode="json") for row in (parent, child))
        except (ValidationError, TypeError, ValueError):
            return None
        if parent["id"] != parent_id or child["id"] != child_id:
            return None
        if parent["site_id"] != child["site_id"] or parent["integration_id"] != child["integration_id"]:
            return None
        iid, sid = child["integration_id"], child["site_id"]
        config, site = self.store.get("integration", iid) or {}, self.store.get("site", sid) or {}
        if not (
            config.get("enabled")
            and site.get("source") == "VENDOR_CLOUD"
            and site.get("integration_id") == iid
            and config.get("vendor") == site.get("vendor")
        ):
            return None
        bindings = []
        identities = []
        for device in (parent, child):
            if (
                device.get("metadata", {}).get("discovery_missing")
                or device.get("identity", {}).get("vendor") != config["vendor"]
            ):
                return None
            key = entity_id(iid, "binding", device["vendor_id"])
            binding = self.store.get("binding", key) or {}
            if not (
                binding.get("device_id") == device["id"]
                and binding.get("site_id") == sid
                and binding.get("integration_id") == iid
                and binding.get("vendor_device_sn") == device["vendor_id"]
                and binding.get("source") == "VENDOR_CLOUD"
                and binding.get("telemetry_enabled")
            ):
                return None
            bindings.append(key)
            # Poll receipt/last_seen/online changes do not alter structural membership.
            identities.append(
                {
                    k: device.get(k)
                    for k in ("id", "site_id", "integration_id", "vendor_id", "type", "identity")
                }
            )
        return {
            "revisions": self.store.object_revisions(
                {"site": [sid], "integration": [iid], "binding": bindings}
            ),
            "identities": identities,
            "credential_revision": config.get("credential_revision"),
        }

    def reconcile(self, config, observed):
        """Called inside the same atomic discovery transaction, after all devices."""
        by_serial = {item[0].vendor_id: item[0] for item in observed}
        planned = {}
        for child, relation in observed:
            if relation is None:
                continue
            parent = by_serial.get(relation.parent_serial)
            if not parent or parent.site_id != child.site_id or parent.id == child.id:
                raise SafetyError("vendor_relationship_invalid")
            planned[child.id] = (parent, child, relation)
        for child_id in planned:
            seen = {child_id}
            cursor = child_id
            while cursor in planned:
                cursor = planned[cursor][0].id
                if cursor in seen:
                    raise SafetyError("vendor_relationship_invalid")
                seen.add(cursor)
        for old in self.store.list("equipment_relationship"):
            if old.get("integration_id") == config["id"]:
                self.store.put("equipment_relationship", old["id"], {**old, "active": False})
        for parent, child, relation in planned.values():
            # A second account cannot replace the primary transport's associations.
            if child.integration_id != config["id"] or parent.integration_id != config["id"]:
                continue
            context = self.context(parent.id, child.id)
            if context is None:
                continue
            self.store.put(
                "equipment_relationship",
                child.id,
                {
                    "id": child.id,
                    "parent_id": parent.id,
                    "site_id": child.site_id,
                    "integration_id": config["id"],
                    "port": relation.port,
                    "evidence_ids": relation.evidence_ids,
                    "context": context,
                    "observed_at": utcnow().isoformat(),
                    "quality": "VENDOR_REPORTED",
                    "control_eligible": False,
                    "active": True,
                },
            )

    def children(self, parent):
        """Current primary bindings only; never read vendor transport or infer links."""
        with self.store.transaction():
            result = []
            adapter = self.controller.adapters.get(parent.integration_id)
            rows = (
                self.store.list("equipment_relationship")
                if adapter is not None and getattr(adapter, "inventory_ready", True) is True
                else []
            )
            by_parent = {}
            for row in rows:
                if isinstance(row.get("parent_id"), str):
                    by_parent.setdefault(row["parent_id"], []).append(row)
            result = self._children(parent, by_parent, {parent.id}, 0)
            return {
                "parent_id": parent.id,
                "site_id": parent.site_id,
                "children": result,
                "quality": "VENDOR_REPORTED",
                "control_eligible": False,
            }

    def display_links(self, devices):
        """Scoped, qualified direct links for shared inventory labels.

        Reuse the bounded forest qualification instead of exposing raw discovery
        metadata or decoding relationships from a vendor serial. No I/O or grant.
        """
        sites = {}
        for device in devices:
            sites.setdefault(device.site_id, []).append(device)
        rows_by_site = {}
        for row in self.store.list("equipment_relationship"):
            if isinstance(row, dict) and row.get("site_id") in sites:
                rows_by_site.setdefault(row["site_id"], []).append(row)
        result = {}

        def visit(node):
            if node["parent_id"] is not None:
                result[node["id"]] = {"parent_id": node["parent_id"], "port": node["port"],
                                      "quality": "VENDOR_REPORTED", "control_eligible": False}
            for child in node["children"]:
                visit(child)

        for site_id, members in sites.items():
            for root in self.forest(site_id, members, relationships=rows_by_site.get(site_id, []))["roots"]:
                visit(root)
        return result

    def _qualified_child(self, parent, row):
        """The same current-primary/ABA fence for detail and scoped diagrams."""
        child_id, port = row.get("id"), row.get("port")
        adapter = self.controller.adapters.get(parent.integration_id)
        if (
            not isinstance(child_id, str)
            or row.get("parent_id") != parent.id
            or row.get("site_id") != parent.site_id
            or row.get("integration_id") != parent.integration_id
            or row.get("active") is not True
            or row.get("quality") != "VENDOR_REPORTED"
            or row.get("control_eligible") is not False
            or adapter is None
            or getattr(adapter, "inventory_ready", True) is not True
            or (port is not None and (not isinstance(port, str) or not re.fullmatch(r"[0-9]{1,2}", port)))
            or not row.get("context")
            or row["context"] != self.context(parent.id, child_id)
        ):
            return None
        return Device.model_validate(self.store.get("device", child_id))

    def forest(self, site_id, devices, *, relationships=None):
        """One bounded structural projection; no readings, transport or inferred wiring.

        Only supplied site members may enter the index. Qualification is shared
        with device detail; credentials/bindings/site revisions include ABA. The
        200-node/four-edge display budget never hides other inventory members:
        omissions and truly unlinked equipment are returned separately.
        """
        with self.store.transaction():
            scoped = {d.id: d for d in devices if d.site_id == site_id}
            candidates, ambiguous = {}, set()
            for row in self.store.list("equipment_relationship") if relationships is None else relationships:
                if not isinstance(row, dict):
                    continue
                child_id, parent_id = row.get("id"), row.get("parent_id")
                if not isinstance(child_id, str) or not isinstance(parent_id, str):
                    continue
                if child_id not in scoped or parent_id not in scoped:
                    continue
                if self._qualified_child(scoped[parent_id], row) is None:
                    continue
                if child_id in candidates:
                    ambiguous.add(child_id)
                candidates[child_id] = row
            for child_id in ambiguous:
                candidates.pop(child_id, None)

            # Reject corrupt cycles/over-depth ancestry in bounded walks. A bad
            # descendant cannot loop the renderer or manufacture a new root.
            qualified = {}
            for child_id, row in candidates.items():
                seen, cursor = {child_id}, child_id
                for _ in range(4):
                    if cursor not in candidates:
                        break
                    cursor = candidates[cursor]["parent_id"]
                    if cursor in seen:
                        break
                    seen.add(cursor)
                if cursor not in candidates:
                    qualified[child_id] = row

            by_parent, members = {}, set()
            for child_id, row in qualified.items():
                by_parent.setdefault(row["parent_id"], []).append(row)
                members.update((row["parent_id"], child_id))
            for rows in by_parent.values():
                rows.sort(key=lambda r: (r.get("port") is None, int(r.get("port") or 0), r["id"]))
            visited = set()

            def project(device_id, parent_id=None, port=None):
                if device_id in visited or len(visited) >= 200:
                    return None
                visited.add(device_id)
                children = [
                    child
                    for row in by_parent.get(device_id, [])
                    if (child := project(row["id"], device_id, row.get("port"))) is not None
                ]
                return {"id": device_id, "parent_id": parent_id, "port": port, "children": children}

            roots = [
                root
                for device_id in sorted(members - qualified.keys())
                if (root := project(device_id)) is not None
            ]
            omitted = sorted(members - visited)
            return {
                "site_id": site_id,
                "roots": roots,
                "unlinked_ids": sorted(scoped.keys() - members),
                "omitted_ids": omitted,
                "truncated": bool(omitted),
                "quality": "VENDOR_REPORTED",
                "control_eligible": False,
            }

    def _children(self, parent, by_parent, ancestors, depth):
        result = []
        for row in by_parent.get(parent.id, []):
            child_id = row.get("id")
            if not isinstance(child_id, str) or child_id in ancestors or len(ancestors) >= 200:
                continue
            child = self._qualified_child(parent, row)
            if child is None:
                continue
            ancestors.add(child.id)
            latest = self.controller.latest(child)
            reported = latest.get("reported") or {}
            result.append(
                {
                    "id": child.id,
                    "parent_id": parent.id,
                    "site_id": child.site_id,
                    "type": child.type,
                    "vendor_id": child.vendor_id,
                    "name": child.name,
                    "port": row.get("port"),
                    "reported_information": self.controller.reported_information(child),
                    "children": self._children(child, by_parent, ancestors, depth + 1) if depth < 3 else [],
                    "reading": {
                        "soc_pct": reported.get("battery_soc_pct"),
                        "power_kw": reported.get("battery_power_kw"),
                        **{
                            k: latest.get(k)
                            for k in ("received_at", "receipt_valid_until", "receipt_expired")
                        },
                        "quality": "VENDOR_REPORTED",
                        "control_eligible": False,
                    },
                }
            )
        return result
