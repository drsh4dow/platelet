# Partial-order reduction: gate it by property

**Pilot on expensive, terminating safety models.** [walk.blood](../../src/shared/proof/walk.blood) already merges equal states and caches successors for liveness. Count avoided calls to `Model.step`, not permutations. Add an opt-in sibling to `proof.spec` that selects actions **before** stepping. Keep the exact breadth-first walker as the oracle.

## First implementation

- Start with a fixed set of independent finite scripts. Prove each action advances its own script, preserves other scripts’ enabledness (including refusals), and commutes with every other script’s action to the same complete state and observable effects. Require local safety checks evaluated at every local prefix; a predicate spanning scripts can fail only at a skipped intermediate state. Run one script at a time. Fall back to full exploration for unknown dependencies, shared queues, clocks, allocation, or global checks. Audit diamonds exhaustively on small instances; sampled diamonds cannot establish independence.
- For interacting models, require a persistent set: along **every** path avoiding the chosen set, all intervening actions must remain independent of the chosen actions. Include dependencies that can become enabled later. Preserve deadlocks and expand fully when uncertain. For terminating stateless schedule replay, [Abdulla et al., POPL 2014](https://user.it.uu.se/~parosha/publications/papers/popl2014.pdf) use source sets and wakeup trees to avoid redundant traces. Their trace bound does not imply a speedup over state caching.
- **Keep liveness exact.** A future cyclic reducer needs a cycle proviso preventing indefinite postponement, visibility for every property label, and label-preserving intermediate paths when reordering ([Neele, Valmari & Willemse](https://arxiv.org/abs/1910.09829)). Also prove preservation of fair executions, including law enabledness and occurrence: deleting an outgoing edge can change weak fairness. A DFS stack proviso cannot be copied into this breadth-first walker.

## Examples and acceptance gates

Four independent ten-step scripts give 11⁴ = 14,641 states and 4 × 10 × 11³ = 53,240 edges versus 41 states and 40 edges in serial order. This synthetic case saves 1,331× in steps. For 100× end-to-end at that ratio, unaffected time must be below 0.93% even before reducer overhead. Measure matched wall time, step calls, replayed turns, states and edges per proof and across the suite.

In [agency_proof_tests.blood](../../src/compositor/core/sim/agency_proof_tests.blood), `Ask; Turn` applies focus while `Turn; Ask` leaves it pending. Keep both orders. Even the model self-loop `Stranger` must reach the real implementation to catch `AcceptStranger`. Keep every conformance edge and require all three injected bugs to fail at their expected operation and kind.

Keep [walk_tests.blood](../../src/shared/proof/walk_tests.blood) unchanged: exact state/edge counts, ordered successors, violation details and both weakly fair lamp verdicts (eventual dark passes; eventual light fails). Record reduced counts separately. Compare small full/reduced verdicts, replay witnesses on the original model, and inject a cross-script invariant failing only in an omitted order to verify fallback. Retain full runs wherever exact counts, shortest witnesses or coverage are contractual.
