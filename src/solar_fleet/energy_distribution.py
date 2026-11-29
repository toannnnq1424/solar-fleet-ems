"""Vendor-neutral, read-only energy distribution contract (kWh).

Adapters supply explicitly attributed energy, never allocations inferred from
independent generation/import/battery totals. No control eligibility is implied.
"""
import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class EnergySplit(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    status: Literal["REPORTED", "INCOMPLETE", "INVALID"] = "INCOMPLETE"
    total_kwh: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    parts_kwh: dict[Literal["load", "grid", "pv_storage", "generator"], float | None] = Field(default_factory=dict)

    @model_validator(mode="after")
    def finite_parts(self):
        if any(value is not None and (not math.isfinite(value) or value < 0) for value in self.parts_kwh.values()):
            raise ValueError("invalid_energy_distribution")
        if self.status == "REPORTED":
            if self.total_kwh is None or not self.parts_kwh or any(value is None for value in self.parts_kwh.values()):
                raise ValueError("incomplete_energy_distribution")
            if not math.isclose(sum(self.parts_kwh.values()), self.total_kwh, abs_tol=0.02, rel_tol=0.0001):
                raise ValueError("unbalanced_energy_distribution")
        return self


class EnergyDistribution(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    ac_generation: EnergySplit
    consumption: EnergySplit

    @model_validator(mode="after")
    def channel_identity(self):
        if set(self.ac_generation.parts_kwh) != {"load", "grid"}:
            raise ValueError("invalid_ac_distribution_channels")
        if set(self.consumption.parts_kwh) != {"pv_storage", "grid", "generator"}:
            raise ValueError("invalid_consumption_distribution_channels")
        return self
