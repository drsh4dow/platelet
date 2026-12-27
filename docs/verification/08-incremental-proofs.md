# 08 · Incremental proofs and reusable evidence

**Pilot per-model reuse before changing solvers.** Platelet can reuse a checked safety result across unrelated edits. After a relevant edit, the old proof becomes a candidate to validate. The distinction matters because [Platelet’s standards](../../CODING_STANDARDS.md#verification) also require liveness and evidence that tests catch faults.

## First experiment: frame replies

[`AnswerModel`](../../src/compositor/core/frame/output_tests.blood) drives real `Core` handlers on a reconstructed desktop with one window and one monitor. It tracks one outstanding request **per worker**: [a painter question can coexist with a card flip](../../src/compositor/core/frame/output.blood). A single shared “busy” flag would lose legal behavior.

1. **Save a safety certificate.** Export the complete visited set `R` as canonical `AnswerState` values. A separate checker must establish `init ⊆ R`, run `check` on every member, and regenerate every action and step from the current model, requiring every returned successor to belong to `R`. Induction then covers all reachable states, even if `R` contains extras. Never trust the saved edge list for completeness. Execute actions returning `.None` too: `run_answer` checks a contradictory painter reply for terminal `.Malformed` before discarding that edge.
2. **Keep replay independent of scratch state.** Use fresh desktops for reference transitions. The existing fresh-versus-restored test samples a drawing state under both lock values; it does not establish restoration for every reachable state. A mismatch requires fixing the fixture. The certificate covers the fixture only; applying it to arbitrary desktops requires showing that omitted state cannot introduce unmodeled behavior.
3. **Separate outcomes.** If closure fails, explore again: the failing predecessor may itself be unreachable. For planted faults such as `.BelievesAnySlot`, store an initial state and action trace; replay through enabled actions and require the expected failure ID. Keep the mutation and clean runs separate. A timeout, truncated search or stale trace earns no pass.

[Certifaiger and Cerbtora](https://doi.org/10.1007/978-3-032-32589-1_17) demonstrate independent witness checking for hardware models. The explicit set above is a proposed Blood analogue. It still trusts the compiler, model and property code. Full replay can cost almost as much as exploration when `Core` calls dominate.

## Reuse across edits

Key a trusted checked result by the transitive compiled inputs (including services, generated code and dependencies), toolchain, target, flags, checker, model, bounds, initial states, actions, property, fairness and mutation mode. Start conservatively with the whole dependency closure. Missing dependencies or untrusted artifacts require rechecking. A changed `SLOTS` can add actions even when every old edge still passes.

For finer reuse, split the argument at the worker interface. Following [Cobleigh, Giannakopoulou and Păsăreanu](https://ntrs.nasa.gov/api/citations/20030017771/downloads/20030017771.pdf), prove both:

- Under an explicit set of allowed reply histories `A`, the output controller preserves the request and stale-reply rules.
- All histories produced by the surrounding services and dispatcher, projected onto the same events, belong to `A`.

Include submission identity, slot, refusal, pause and lock ordering. Retain adversarial malformed and late replies in the robustness checks. After a service edit, reprove the second obligation; reuse the first only if its inputs and contract remain unchanged. Keep end-to-end checks until the projection covers all relevant interactions. A safety contract allows silence forever. Eventual presentation needs separate progress evidence under explicit scheduling and reply assumptions; preserve existing liveness checks.

For a future symbolic encoding, [Dureja and Rozier’s FuseIC3](https://doi.org/10.1007/s10703-022-00389-5) repairs reachable-state approximations across related models. Reuse intermediate clauses as search hints. Accept a final invariant `I` only after checking initiation, transition closure and implication of the current safety property. Translation from Blood adds a correctness obligation; the paper’s benchmarks do not predict Platelet speedups.

## What would justify 100×?

For a serial baseline, let `f` be the fraction of original wall time avoided and `h` the added fraction for hashing, I/O and validation. Speedup is `1 / (1 − f + h)`. At 0.5% overhead, 100× requires avoiding **99.5%** of baseline time. Count time saved, not cache hits.

Compare identical obligations on cold runs, unrelated edits, handler edits and contract changes. Report median and p95 end-to-end times, certificate bytes, replay time and fallback rate. Cross-check warm results against clean runs, including mutation failures. A 100× warm result would say nothing about cold verification. No Platelet speedup was measured here.