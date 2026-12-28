# Invariants

## State and effects

- Give each fact one writer. Derive other views. Bound caches, track every input and invalidation, and compare reused results with cold runs.
- Identical state and ordered observations must produce identical decisions and ordered effects. Pass time, readiness, randomness and replies explicitly. Keep policy pure and interchangeable. Give live and simulated services the same observable contract.
- Track each request’s owner, generation, acceptance and cancellation. Recheck authority before acting. Handle missing, duplicate and late replies without exposing content or releasing storage still in use.

For example, only an accepted app image acquires a [display read](../GLOSSARY.md). [Readers.hear](../src/compositor/core/frame/readers.blood) must preserve outstanding reads on an unknown result, even when submissions share storage.

## Trust boundaries

- Set `caps` explicitly. Even with `caps: []`, callers can supply services through `needs`. Review providers and transitive grants. Native code has process rights. Enforce desktop authorization at the operation.
- Check ABI layout against system headers, callback threads, handle lifetimes and teardown. Exercise missing libraries and failed initialization. Resolve [purity](../tools/purity/main.blood) conflicts with maintainers.
- Validate external messages, files, environment and driver replies before mutation. Check framing, lengths, arithmetic, identity, permissions and descriptor counts. Dispose of rejected transfers. Deny uncertain access. Handle malformed input without trapping.
- Bound hostile keys by size and count. Use `std.SecureMap` or a small bounded sorted vector. Keep Linux filename bytes separate from display text. Exclude secrets, private input and captured content from logs and fixtures.

## Bounds and recovery

- Bound work, bytes and resources per producer and globally, including retries and cleanup. Derive limits from protocol or measured demand. Test the last slot, refusal and recovery.
- Release or transfer each resource exactly once, including on partial failure. A reused descriptor number conveys no ownership. Keep correctness checks enabled in release builds.
- Bound batches for fairness. Leave pending work runnable. Every wait needs a wake source or deadline and a cancellation path. Sleep when idle.

## Hot paths

Steady-state compositor input, client dispatch, frame decisions and other identified deadline-critical operations must **never block, allocate on the heap or copy buffers**. This includes saturation, refusal and recovery after warm-up.

Reuse storage and skip [redundant work](../src/compositor/core/sim/costs_tests.blood). Bound setup, background work and required transfers separately. Include them in [end-to-end measurements](workflow.md#measurement).
