# OmniNode Founding Engineer Evaluation — Submission

---

## Deliverable 1: Code

See repository. CI output summary:

```
ruff format    PASS  — 12 files already formatted
ruff lint      PASS  — All checks passed
mypy strict    PASS  — Success: no issues found in 8 source files
check-local-paths      PASS  — No local path violations found
validate-string-versions  PASS  — String Version Validation PASSED
onex-validate-topics   PASS  — OK: 0 topic(s) validated
pytest         PASS  — 25 passed in 14.10s
coverage       PASS  — 97.58% (threshold: 75%)
```

---

## Deliverable 2: Feature Proposal Write-Up

**What I built:** `NodeContractDriftDetector` — a COMPUTE node that takes a
loaded ONEX contract and a previously pinned canonical hash, and produces a
structured `ModelContractDriftOutput` classifying changes as `BREAKING`,
`ADDITIVE`, or `NON_BREAKING`. There are two entry points: a fast hash-only
path (`contract_drift`) for CI gates, and a field-level diff path
(`analyze_drift_with_pinned_contract`) for diagnostics when the pinned
contract dict is available.

**Why this feature:** In Phase 1 I identified that the system has no mechanism
to detect when a deployed contract has silently changed. In OmniNode, a
contract is behavior — changing `algorithm.algorithm_type` in a running system
is a behavioral change, not a config tweak. Without drift detection, a contract
YAML edit can break running workflows silently, with no structural enforcement
stopping it. This is the lowest-cost guard against that failure mode, and it
directly exercises the canonical serialization infrastructure that is already
there.

**Why it matters to OmniNode specifically:** The `ProtocolCanonicalSerializer`
already exists precisely because deterministic hashing of mutable state is a
solved problem OmniNode cares about. This feature extends that guarantee from
in-memory state to stored contracts. It is a natural next layer of the same
idea. The output model also plugs directly into the intent/event architecture —
a BREAKING severity report is a natural candidate for an INTENT that an EFFECT
node acts on (block deploy, page on-call, etc.).

**Key tradeoffs:** The hash-only path reports BREAKING on any change, including
typo fixes. That is intentional — if you only have a hash, you cannot tell what
changed, so conservative is correct. The field-level path requires the caller
to store both the hash and the contract snapshot; I chose not to build that
storage layer (that is an EFFECT node problem, not a COMPUTE node problem). The
breaking/non-breaking classification is path-based, not semantic — renaming a
field looks like remove+add, which is correctly flagged as BREAKING even if the
caller intended it as a non-breaking rename.

**What I would change with more time:** Inject `ProtocolCanonicalSerializer`
via the container instead of using my own SHA-256 implementation — the real
serializer handles volatile field suppression that mine does not. Add a REDUCER
node that accumulates drift history per contract. Add a YAML contract for the
node itself (`contracts/compute/contract_drift_detector.yaml`). Make
`_BREAKING_ROOT_KEYS` configurable via the contract's `algorithm.config`
rather than hardcoded.

---

## Deliverable 3: Claude Code Workflow Note

I used Claude Code as a senior pairing tool, not a code generator to consume
uncritically. The workflow split roughly 60/40 — Claude generated about 60% of
the code (initial models, test scaffolding, CI yaml structure), and I directed,
corrected, and wrote the remaining 40%.

**Where it helped:** Speed on structure. Setting up the directory layout,
pyproject.toml with the right uv source configuration, and the initial pydantic
models took seconds instead of minutes. The test file scaffolding was also
faster to generate and edit than to write from scratch.

**Where it needed redirection:** The initial node implementation imported
`analyze_drift_with_pinned_contract` but never used it — ruff caught this
immediately. The enum classes used `(str, Enum)` instead of `StrEnum` — also
caught by ruff (UP042). The test file imported `pytest` but did not use it
directly. These are all the kind of "forgot to clean up" mistakes that a fast
generator makes and that I caught in the first lint pass.

**What I corrected manually:** The node implementation got the computation
registry calling convention wrong on the first pass. `NodeCompute._execute_sequential_computation()` calls `computation_func(input_data.data)` — passing the unwrapped data, not the `ModelComputeInput` wrapper.
The initial draft returned a `ModelComputeOutput` from the registered function,
which would have produced a double-wrapped result. I caught this by reading the
actual `node_compute.py` source and rewrote the node accordingly.

I also rewrote the severity logic in `_determine_severity()`. The initial draft
handled BREAKING and ADDITIVE correctly but got the NON_BREAKING + STANDARD
sensitivity interaction wrong. I also chose to split `analyze_drift` (hash-only)
from `analyze_drift_with_pinned_contract` (full diff) — the initial draft tried
to combine them in one function with a conditional, which made the API surface
ambiguous.

**Rough breakdown:** Models — 80% Claude. Handler logic — 50% Claude, 50% me
(severity classification rewritten). Node shell — first draft Claude, final
version me (after catching the calling convention bug). Tests — 70% Claude,
30% me (added sensitivity permutation tests and integration test structure).
CI yaml — 90% Claude. pyproject.toml — 60% Claude (I corrected the uv source
syntax and package name conventions).

**Overall:** The tool is fast and good at structure. It is not good at subtle
behavioral correctness on first pass. The right workflow is to let it build the
skeleton, then own the logic layer yourself. I steered it throughout rather than
consuming output.

---

## Deliverable 4: Validation and CI Note

**What I enabled:** ruff (format + lint), mypy strict, pytest with 75% coverage
floor, and three OmniNode CLI guardrails from `omnibase_core`: `check-local-paths`,
`validate-string-versions`, `onex-validate-topics`.

**What failed first:** ruff lint caught four issues on the first run:
- `UP042` — enums should use `StrEnum` not `(str, Enum)` (two occurrences)
- `F401` — unused import (`analyze_drift_with_pinned_contract` in the node)
- `I001` — unsorted import block in the test file
- `F401` — unused `pytest` import in the test file

Three were auto-fixed with `ruff check --fix`. The StrEnum change was manual
(two-line edit). All caught before any code review — exactly the right place.

**OmniNode guardrail experience:** `check-local-paths` passed cleanly.
`validate-string-versions` had a platform issue on Windows: the tool prints
emoji (`✅`) which the default Windows console encoding (cp1252) cannot encode.
Solved with `PYTHONIOENCODING=utf-8`. This is a real friction point for
Windows-based contributors — the tool should check `sys.stdout.encoding` before
emitting non-ASCII characters, or use ASCII-safe output on non-UTF-8 terminals.
`onex-validate-topics` ran as a no-op since this package does not define event
topics yet.

**Most valuable checks:** mypy strict. It caught zero issues, which meant my
type annotations were correct from the start — but having it set to strict means
`dict[str, Any]` is a documented decision, not an accident. The coverage floor
(75%) is also the right forcing function — it meant I had to write tests for
all the sensitivity permutations, not just the happy path.

**Checks that felt noisy:** `validate-string-versions` with `src/` as the
argument gives `Warning: Unsupported file type: src` before passing. The tool
expects a file glob, not a directory. Minor UX issue but it makes the output
look like something is wrong when it is not. `onex-validate-topics` with zero
topics produces `OK: 0 topic(s)` — unclear whether that is a pass or a skip.

**Do I understand why they exist:** Yes. `check-local-paths` prevents
`/Users/dev/myproject/...` paths from hardcoding into test fixtures.
`validate-string-versions` enforces that version strings are in the right format
before they get serialized into contract metadata and cause downstream parsing
failures. `onex-validate-topics` enforces that event topic names follow the
`domain.entity.action` convention, which matters when Kafka routing rules match
against those names. These are not bureaucratic friction — they catch real
classes of error that are otherwise invisible until production.

---

## Deliverable 5: Assumptions I Made

I assumed `ModelONEXContainer()` can be constructed with `enable_service_registry=False`
without crashing — confirmed correct once I found the constructor signature.
The CLAUDE.md says "always use ModelONEXContainer" but there is no minimal
instantiation example for testing. I assumed the default would work and it did.

I assumed `compute_canonical_hash` with sorted JSON is a reasonable proxy for
`ProtocolCanonicalSerializer.canonicalize_for_hash()`. The real implementation
suppresses volatile fields (timestamps, hashes) before hashing. For stored
contracts without volatile fields, they are equivalent. For contracts with
timestamp metadata, mine would produce spurious drift signals.

I assumed `_BREAKING_ROOT_KEYS` as a hardcoded frozenset is acceptable for v1.
The team might want per-contract-type configuration of what counts as breaking.
I assumed the computation registry calling convention (`computation_func(input_data.data)`)
based on reading `_execute_sequential_computation` — this turned out to be
correct, but it is not documented anywhere external to the source.

I assumed the node test integration path would work without a full Kafka/Postgres
runtime. The `ModelONEXContainer(enable_service_registry=False)` approach
confirmed this — the container gracefully degrades when optional services are
absent.

---

## Deliverable 6: Honest OmniNode Feedback

**What worked well:** The four-node separation actually holds under pressure.
When implementing, I never had to argue with myself about where logic should
live — the COMPUTE/EFFECT/REDUCER/ORCHESTRATOR split made those decisions
obvious. That is a sign the architecture is real, not aspirational. The exported
CLI validators (`check-local-paths`, `validate-string-versions`) are the right
model for distributing guardrails to consumer repos — ship the tool, not the
config file.

**What was confusing:** The handler calling convention is not documented for
external implementors. `NodeCompute.process()` calls
`resolved_handler(self, input_data)` for contract-driven dispatch, but
`_execute_sequential_computation` calls `computation_func(input_data.data)` for
registry-based dispatch. These are different signatures. An external node author
has to read the source to figure this out. One sentence in CLAUDE.md would
have saved 20 minutes.

**What slowed me down:** Finding `ModelONEXContainer`'s constructor signature.
The CLAUDE.md says "always use ModelONEXContainer" but provides no minimal
instantiation example for testing. The gap between "use this class" and "here
is how to construct one in an isolated test" is real documentation debt that
every external node author will hit.

Also: `omnibase_core` uses `name = "omnibase_core"` (underscore) in its
pyproject.toml while its own optional dep uses `omnibase-spi` (hyphen). pip and
uv normalize these, so it works, but it creates confusion when writing the
dependency spec in a consumer repo.

**If I joined and had two weeks, what I would improve first:**

Days 1–2: Fix the thread-safety gap in `ContractLoaderCache` and the
topic-pattern mutation in `mixin_handler_routing.py`. These are latent bugs
that will manifest under production load and are straightforward to fix with an
`RLock`.

Days 3–5: Write the external node author guide — specifically the handler
calling convention, a minimal `ModelONEXContainer` test fixture, and a working
example of a custom COMPUTE node with tests that pass `make ci-fast`. Right now
the only way to learn this is to read the source.

Week 2: Tackle the mutable FSM in `NodeReducer`. The "MVP trade-off" comment
has been in the code long enough that it needs a deadline, not a note. In a
distributed system doing intent replay, mutable FSM state is a non-determinism
bug waiting to surface under the worst possible conditions.
