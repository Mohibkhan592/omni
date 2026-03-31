# SPDX-FileCopyrightText: 2025 onex-contract-drift contributors
# SPDX-License-Identifier: MIT

"""Output models for contract drift detection."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class EnumDriftSeverity(StrEnum):
    """Severity of detected contract drift, ordered by impact.

    NONE         – hashes match; no changes detected.
    NON_BREAKING – changes to low-impact paths (description, metadata, docs).
    ADDITIVE     – new optional fields added; existing consumers unaffected.
    BREAKING     – fields removed, types changed, or algorithm/schema modified.
    """

    NONE = "NONE"
    NON_BREAKING = "NON_BREAKING"
    ADDITIVE = "ADDITIVE"
    BREAKING = "BREAKING"


class ModelFieldChange(BaseModel):
    """A single field-level change between the current and pinned contract."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    path: str = Field(description="Dot-separated path to the changed field, e.g. 'algorithm.type'.")
    change_type: str = Field(description="One of: 'added', 'removed', 'modified'.")
    old_value: Any = Field(default=None, description="Value in the pinned contract.")
    new_value: Any = Field(default=None, description="Value in the current contract.")
    is_breaking: bool = Field(
        description="True when this change is likely to break existing consumers."
    )


class ModelContractDriftOutput(BaseModel):
    """Full drift report produced by NodeContractDriftDetector."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    contract_name: str
    severity: EnumDriftSeverity
    current_hash: str = Field(description="Canonical hash of the current contract.")
    pinned_hash: str = Field(description="Hash supplied in the input (baseline).")
    drift_detected: bool
    field_changes: list[ModelFieldChange]
    breaking_changes: list[str] = Field(description="Human-readable summaries of breaking changes.")
    additive_changes: list[str] = Field(description="Human-readable summaries of additive changes.")
    non_breaking_changes: list[str] = Field(
        description="Human-readable summaries of non-breaking changes."
    )
    summary: str = Field(description="One-line human-readable summary of the drift report.")
