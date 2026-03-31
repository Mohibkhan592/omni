# onex-contract-drift

Contract drift detection for OmniNode ONEX contracts.

Detects when a deployed contract has drifted from its pinned baseline,
classifying changes as `BREAKING`, `ADDITIVE`, or `NON_BREAKING`.

## Install

```bash
uv add onex_contract_drift
```

## Quick start

```python
from onex_contract_drift import (
    analyze_drift_with_pinned_contract,
    compute_canonical_hash,
    ModelContractDriftInput,
    EnumDriftSeverity,
)

# Pin the contract at deploy time
pinned = {"name": "my_transform", "type": "COMPUTE", "algorithm": {...}}
pinned_hash = compute_canonical_hash(pinned)

# Later — check for drift
current = load_contract("contracts/my_transform.yaml")
drift_input = ModelContractDriftInput(
    contract_name="my_transform",
    current_contract=current,
    pinned_hash=pinned_hash,
)
report = analyze_drift_with_pinned_contract(drift_input, pinned)

if report.severity == EnumDriftSeverity.BREAKING:
    raise RuntimeError(f"Contract drift: {report.summary}")
```

## ONEX node usage

```python
from omnibase_core.models.compute.model_compute_input import ModelComputeInput
from onex_contract_drift.nodes.node_contract_drift_detector import NodeContractDriftDetector
from onex_contract_drift.models.model_drift_input import ModelContractDriftInput

node = NodeContractDriftDetector(container)
result = await node.process(
    ModelComputeInput(
        data=ModelContractDriftInput(...),
        computation_type="contract_drift",
    )
)
report = result.result
```

## Local validation

```bash
uv sync --all-extras
uv run pytest tests/ --cov
uv run mypy src/onex_contract_drift
uv run ruff check src/ tests/
uv run ruff format --check src/ tests/
# OmniNode guardrails (from omnibase_core):
uv run check-local-paths src/ tests/
uv run validate-string-versions src/
```
