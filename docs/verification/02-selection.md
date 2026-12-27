# Safe regression test selection for Platelet

**Keep the full gate.** Use selection for early feedback until every omitted result has a defensible reuse rule. [Rothermel & Harrold](https://doi.org/10.1145/248233.248262) require selecting every test whose behavior could change under controlled execution. A fresh random sample, timing race or shared process state breaks that premise. See `CODING_STANDARDS.md` § Verification.

**790 s → 7.9 s** leaves 1% of baseline wall time. On the same hardware, selection, compilation, startup and selected execution together must fit 7.9 s. With 2 s overhead, only 5.9 s remain. Count elapsed time by change class, including fallbacks; report warm and cold p50/p95 separately. A change affecting every test defeats a universal 100× guarantee from selection alone.

## What to borrow

| Working example | Platelet application |
|---|---|
| [STARTS](https://doi.org/10.1109/ASE.2017.8115710) builds a static class dependency graph. | Start with reverse transitive package dependencies. Safe over-selection is preferable to missing indirect consumers. |
| [Ekstazi](https://doi.org/10.1145/2771783.2771784) records executable and external file dependencies per test. [Go’s test cache](https://pkg.go.dev/cmd/go#hdr-Test_packages) also checks consulted environment variables and in-module files. | Record resource inputs alongside code. A previous trace alone cannot establish complete coverage of host effects. |
| [DIRTS](https://mediatum.ub.tum.de/doc/1700051/document.pdf) adds edges for injected implementations missed by ordinary Java analysis. | Audit Blood service providers, callbacks and generated implementations before narrowing below packages. Java results provide design guidance; Platelet needs its own validation. |

## Blood 0.0.25 boundary

`workspace.blood` pins 0.0.25. Its `blood guide testing` describes non-test file targeting as sibling tests plus one-hop callers; `--all-reaching` widens selection. Use `blood test --list` to inspect membership. `--exact`, tags and name filters express intent. `blood map --deps` and `blood show --callers --kind all` expose dependency information (see each command’s help). These interfaces document no complete cross-revision invalidation contract for deleted edges, external inputs or native code.

For example, `src/compositor/core/core.blood` isolates decisions behind services. Its consumers include `src/compositor/platelet/seed_tests.blood` via `src/compositor/platelet/package.blood`, which also declares FFI and host capabilities. A core edit must reach those downstream simulations even if local siblings match.

## Rollout

1. From a passing full baseline, inventory test identities and configurations. Diff actual workspace contents including new and deleted files. Traverse the union of old and new manifest graphs backwards from changed packages; include their own tests and every dependent package’s tests. Reconcile against current discovery. Missing baseline, unexplained empty selection, unresolved edges, toolchain, workspace, lockfile or global input changes trigger a full run.
2. Reuse a pass only for isolated deterministic tests with identical complete inputs, including runner, target, flags, seeds, trials and fixtures. Always run new, changed, failed and unclassified tests. Preserve fresh sampling and all existing checks. Run entire interacting cohorts when isolation is uncertain; fall back globally if effects cross unknown boundaries.
3. Shadow the selector against full runs with `BLOOD_NO_VERDICT_CACHE=1` and time phases with `BLOOD_TEST_PROFILE=1` (`blood test -h`). Exercise deletions, provider swaps, fixture edits and seeded faults across package boundaries. Any missed failure blocks promotion. Agreement measures risk; it cannot prove completeness. If fixed costs alone exceed budget, prioritize runner and compilation reuse.
