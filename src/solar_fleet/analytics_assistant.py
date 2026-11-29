"""Internal deterministic assistant with an explicitly disabled provider boundary."""
from __future__ import annotations

from typing import Protocol

from pydantic import Field

from .domain import Model, SafetyError
from .semantic_analytics import INTENTS, PROVIDER_STATUS, AnalyticsQuery


class AssistantQuery(Model):
    question: str | None = Field(default=None, max_length=1000)
    intent: str | None = Field(default=None, max_length=40)
    start: str | None = None
    end: str | None = None
    device_id: str | None = Field(default=None, max_length=200)
    metric: str | None = Field(default=None, max_length=150)
    limit: int = Field(default=100, ge=1, le=200, strict=True)


class AnalyticalProvider(Protocol):
    """Future opt-in provider accepts an already scoped result, never DB/tools/vault."""
    def summarize(self, result: dict) -> str: ...


class DisabledProvider:
    def summarize(self, result: dict) -> str:
        raise SafetyError("llm_provider_unconfigured")


PHRASES = {
    "freshness": "freshness", "data freshness": "freshness", "độ mới dữ liệu": "freshness",
    "coverage": "coverage", "data coverage": "coverage", "độ phủ dữ liệu": "coverage",
    "power": "power", "power history": "power", "công suất": "power",
    "change history": "change_history", "lịch sử thay đổi": "change_history",
}


def answer(service, site_id, who, request: AssistantQuery):
    # Exact phrase matching is intentional. Instructions inside text/data are not tools.
    intent = request.intent or PHRASES.get((request.question or "").strip().lower())
    if intent not in INTENTS:
        return {"schema_version": 1, "state": "CLARIFICATION_REQUIRED", "provider": dict(PROVIDER_STATUS),
                "answer": "Choose freshness, coverage, power, or change_history for this site.",
                "intents": list(INTENTS), "table": {"columns": [], "rows": []}, "sources": [],
                "window": None, "freshness": None, "coverage": None, "truncated": False,
                "limitations": ["Free-form LLM interpretation is unavailable; no provider is configured."]}
    query = AnalyticsQuery.model_validate({**request.model_dump(exclude={"question", "intent"}), "intent": intent})
    result = service.query(site_id, who, query)
    count = len(result["table"]["rows"])
    result.update(state="ANSWERED" if count else "INSUFFICIENT_DATA",
                  answer=(f"{count} {intent} rows from internal observation history. "
                          f"{result['freshness']['unknown_source_count']} scanned observations have no source time. "
                          "Measurement completeness is unknown; see the evidence table and limitations."),
                  advisory_only=True)
    return result
