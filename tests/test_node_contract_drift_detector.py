# SPDX-FileCopyrightText: 2025 onex-contract-drift contributors
# SPDX-License-Identifier: MIT

"""Integration tests for NodeContractDriftDetector.

These tests exercise the full ONEX node wiring (container → node → handler).
They are skipped gracefully if the container cannot be instantiated in the
current environment (e.g. missing optional infra dependencies).
"""

from __future__ import annotations

from typing import Any

import pytest

from onex_contract_drift.handlers.handler_drift_analysis import compute_canonical_hash
from onex_contract_drift.models.model_drift_input import ModelContractDriftInput
from onex_contract_drift.models.model_drift_output import EnumDriftSeverity


@pytest.fixture
def container() -> Any:
    """Minimal ModelONEXContainer for node integration tests."""
    try:
        from omnibase_core.models.container.model_onex_container import (
            ModelONEXContainer,
        )

        return ModelONEXContainer(enable_service_registry=False)
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"ModelONEXContainer unavailable: {exc}")


@pytest.fixture
def node(container: Any) -> Any:
    """NodeContractDriftDetector wired with minimal container."""
    from onex_contract_drift.nodes.node_contract_drift_detector import (
        NodeContractDriftDetector,
    )

    return NodeContractDriftDetector(container)


class TestNodeContractDriftDetectorWiring:
    def test_node_registers_contract_drift_computation(self, node: Any) -> None:
        assert "contract_drift" in node.computation_registry

    def test_node_inherits_builtin_computations(self, node: Any) -> None:
        assert "default" in node.computation_registry
        assert "string_uppercase" in node.computation_registry

    @pytest.mark.asyncio
    async def test_node_process_no_drift(
        self, node: Any, base_compute_contract: dict[str, Any]
    ) -> None:
        from omnibase_core.models.compute.model_compute_input import ModelComputeInput

        pinned_hash = compute_canonical_hash(base_compute_contract)
        result = await node.process(
            ModelComputeInput(
                data=ModelContractDriftInput(
                    contract_name="node_transform_data",
                    current_contract=base_compute_contract,
                    pinned_hash=pinned_hash,
                ),
                computation_type="contract_drift",
            )
        )
        assert result.result.severity == EnumDriftSeverity.NONE
        assert not result.result.drift_detected
        assert result.computation_type == "contract_drift"

    @pytest.mark.asyncio
    async def test_node_process_breaking_drift(
        self, node: Any, base_compute_contract: dict[str, Any]
    ) -> None:
        import copy

        from omnibase_core.models.compute.model_compute_input import ModelComputeInput

        current = copy.deepcopy(base_compute_contract)
        current["algorithm"]["algorithm_type"] = "new_algorithm"
        result = await node.process(
            ModelComputeInput(
                data=ModelContractDriftInput(
                    contract_name="node_transform_data",
                    current_contract=current,
                    pinned_hash=compute_canonical_hash(base_compute_contract),
                ),
                computation_type="contract_drift",
            )
        )
        # Hash-only path → BREAKING when hashes differ
        assert result.result.severity == EnumDriftSeverity.BREAKING
        assert result.result.drift_detected
