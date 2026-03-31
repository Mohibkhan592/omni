# SPDX-FileCopyrightText: 2025 onex-contract-drift contributors
# SPDX-License-Identifier: MIT

"""NodeContractDriftDetector — COMPUTE node for contract drift detection.

This node is a thin ONEX coordination shell.  All business logic lives in
the handler (handler_drift_analysis.py) per OmniNode conventions.

Handler calling convention (NodeCompute internals):
  NodeCompute._execute_sequential_computation() calls:
      computation_func(input_data.data)
  where input_data.data is already the unwrapped ModelContractDriftInput.
  Registered computation functions therefore receive and return raw types —
  NodeCompute.process() wraps the return value in ModelComputeOutput.

Usage
-----
Register the "contract_drift" computation type and invoke via
NodeCompute.process()::

    node = NodeContractDriftDetector(container)
    await node.initialize()
    result = await node.process(
        ModelComputeInput(
            data=ModelContractDriftInput(
                contract_name="my_transform",
                current_contract={...},
                pinned_hash="abc123...",
            ),
            computation_type="contract_drift",
        )
    )
    report: ModelContractDriftOutput = result.result
"""

from __future__ import annotations

from omnibase_core.models.container.model_onex_container import ModelONEXContainer
from omnibase_core.nodes.node_compute import NodeCompute

from onex_contract_drift.handlers.handler_drift_analysis import analyze_drift
from onex_contract_drift.models.model_drift_input import ModelContractDriftInput
from onex_contract_drift.models.model_drift_output import ModelContractDriftOutput


class NodeContractDriftDetector(NodeCompute[ModelContractDriftInput, ModelContractDriftOutput]):
    """COMPUTE node that detects drift between a contract and its pinned baseline.

    Registered computation type:

    - ``contract_drift``
        Hash-only check.  Fast path for CI gates where the full pinned contract
        is not available — reports BREAKING if the hash changed, NONE otherwise.
        For field-level analysis, call analyze_drift_with_pinned_contract()
        from the handler module directly.
    """

    def __init__(self, container: ModelONEXContainer) -> None:
        super().__init__(container)
        # NodeCompute._execute_sequential_computation() calls:
        #   computation_func(input_data.data)
        # So _run receives the unwrapped ModelContractDriftInput and must
        # return the raw result (NodeCompute.process wraps it in ModelComputeOutput).
        self.register_computation("contract_drift", self._run)

    def _run(self, data: ModelContractDriftInput) -> ModelContractDriftOutput:
        """Thin dispatch to the pure analysis handler."""
        return analyze_drift(data)
