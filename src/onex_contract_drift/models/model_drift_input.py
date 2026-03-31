# SPDX-FileCopyrightText: 2025 onex-contract-drift contributors
# SPDX-License-Identifier: MIT

"""Input model for contract drift detection."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class EnumDriftSensitivity(StrEnum):
    """Controls which change categories trigger a non-NONE drift severity.

    STRICT  – flag any structural change, including metadata/docs.
    STANDARD – flag breaking and additive changes only (default).
    LAX     – flag breaking changes only.
    """

    STRICT = "STRICT"
    STANDARD = "STANDARD"
    LAX = "LAX"


class ModelContractDriftInput(BaseModel):
    """Input to the contract drift detector COMPUTE node.

    Consumers supply the current contract (as a raw dict from YAML loading),
    the previously pinned canonical hash, and an optional sensitivity level
    that controls which change categories are surfaced.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    contract_name: str = Field(
        description="Human-readable identifier for the contract being checked."
    )
    current_contract: dict[str, Any] = Field(
        description="Current contract content, e.g. as loaded by ContractLoader."
    )
    pinned_hash: str = Field(
        description=(
            "SHA-256 hex digest of the previously accepted canonical form of this contract. "
            "Produced by compute_canonical_hash() or ProtocolCanonicalSerializer."
        )
    )
    sensitivity: EnumDriftSensitivity = Field(
        default=EnumDriftSensitivity.STANDARD,
        description="Controls which change categories produce a non-NONE severity.",
    )
