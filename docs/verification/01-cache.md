# Blood 0.0.25: what can a warm suite skip?

**Keep the same writable Blood store and run the full selection with default test settings.** Measure unchanged and edited runs separately. A 790 s baseline leaves 7.9 s for *all* remaining work, including checkout validation, cache lookups, compilation and mandatory execution. A 99% hit rate by test count cannot establish a 100× speedup. These are source findings, with no Platelet timings collected.

## What survives an edit?

- **Whole request (`$db/k2-runs`).** An unchanged eligible run can answer before the compiler query. An edit or damaged record forces fallback. Mixed suites allow split replay: Blood's fixture selects three tests, reuses two pure passes and executes the effectful test again, even detecting its subsequent failure. [Replay tests](https://github.com/anomalyco/blood/blob/v0.0.25/compiler/drive/test_run/verdicts_tests.blood#L190-L226) · [split fixture](https://github.com/anomalyco/blood/blob/v0.0.25/compiler/drive/test_run/verdicts_tests.blood#L875-L942)
- **Individual passes (`$db/k2-verdicts`).** Blood keys each pass on the test's transitive dependencies, runtime roots, case ABI, compiler and stage identities, policy and semantic environment settings. Changing a helper can rerun just its callers. Changing timeout or toolchain can miss more broadly. Native inputs can invalidate even pure tests: headers, C sources and library resolution matter; missing proof can prevent reuse. Failures are never cached; a non-pass revokes the corresponding entry. [Key and revocation](https://github.com/anomalyco/blood/blob/v0.0.25/compiler/drive/test_run/verdicts.blood#L1-L44) · [edit and policy tests](https://github.com/anomalyco/blood/blob/v0.0.25/compiler/drive/test_run/verdicts_tests.blood#L56-L189) · [native evidence](https://github.com/anomalyco/blood/blob/v0.0.25/compiler/drive/test_run/native_verdict_tests.blood#L61)
- **Compiler queries.** A repeated green check can skip ingest only if the checkout, store identity and generation, compiler stages, requested roots and parameters, invalidation epoch and underlying cache still validate. A query miss alone says nothing about how many tests must execute. [Query admission](https://github.com/anomalyco/blood/blob/v0.0.25/compiler/query/cache/verdict.blood#L84-L156)

## Measure from the [workspace root](../../workspace.blood)

```sh
blood --version
# Same checkout, store, timeout and environment throughout.
time env BLOOD_TEST_PROFILE=1 BLOOD_NO_VERDICT_CACHE=1 blood test
time env -u BLOOD_NO_VERDICT_CACHE BLOOD_TEST_PROFILE=1 blood test
# Repeat the second command after a local helper edit, then a shared-core edit.
```

The first command after version inspection forces execution and refreshes eligible passes; compiler caches may still be warm. `--frozen` cannot populate verdicts. Record wall time, phases, selected, cached and executed counts for each run. Keep selection and policy identical to the original baseline for a speedup claim. [CLI: `blood test -h`](https://github.com/anomalyco/blood/tree/v0.0.25/compiler/drive) · [cache access](https://github.com/anomalyco/blood/blob/v0.0.25/compiler/drive/test_run/verdicts.blood#L1-L11)

**If mandatory work exceeds 7.9 s**, profile those tests first. Move deterministic decisions into pure tests around [Platelet's core](../../src/compositor/core/core.blood); retain real service integration coverage. Blood requires a cacheable dependency graph, no process state or fibers and a nonempty case span. Forced engines, custom seeds, tracing, `--show-output`, release, guards and sanitizers bypass ordinary pass reuse. Keep those verification lanes and report their timings separately. [Request gate](https://github.com/anomalyco/blood/blob/v0.0.25/compiler/drive/test_run/verdicts.blood#L390-L393) · [per-test gate](https://github.com/anomalyco/blood/blob/v0.0.25/compiler/drive/test_run/verdicts.blood#L1008-L1012)