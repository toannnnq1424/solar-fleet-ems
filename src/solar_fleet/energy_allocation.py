"""Optional vendor-neutral directed interval-energy contract; not wiring or control."""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

AllocationSource = Literal['solar', 'battery', 'grid', 'third_party', 'generator']
AllocationTarget = Literal['battery', 'load', 'grid']
AllocationStatus = Literal['REPORTED', 'EMPTY', 'UNAVAILABLE', 'INVALID']
EnergyValue = Annotated[float, Field(ge=0, allow_inf_nan=False)]


class EnergyAllocationEdge(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, frozen=True)
    source: AllocationSource
    target: AllocationTarget
    energy_kwh: EnergyValue


class EnergyAllocation(BaseModel):
    """Only present edges are known; absent edges must never be inferred as zero."""
    model_config = ConfigDict(extra='forbid', strict=True, frozen=True)
    status: AllocationStatus
    # The database's JSON reader returns arrays as lists. Permit only container
    # conversion here; the nested edges retain strict numeric validation.
    edges: tuple[EnergyAllocationEdge, ...] = Field(default=(), strict=False)
    sources_kwh: dict[AllocationSource, EnergyValue | None] = Field(default_factory=dict)
    targets_kwh: dict[AllocationTarget, EnergyValue | None] = Field(default_factory=dict)

    @model_validator(mode='after')
    def valid_edges(self):
        if (self.status == 'REPORTED') != bool(self.edges):
            raise ValueError('allocation_status_edges_mismatch')
        pairs = {(edge.source, edge.target) for edge in self.edges}
        if len(pairs) != len(self.edges):
            raise ValueError('duplicate_allocation_edge')
        return self
