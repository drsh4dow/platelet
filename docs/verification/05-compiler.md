# Blood 0.0.25: compilation and linking

**Keep the default engine and cohort policy as the baseline.** [Platelet pins 0.0.25](../../workspace.blood#L2). The reported 790 s includes contention; the compiler’s share is unknown. Eliminating compilation alone could reach 7.9 s only if it removed at least 782.1 s from the critical path.

## What Blood already shares

- **Native links.** Compatible tests can share a direct image or LLVM binary. Cohorts are enabled by default. `BLOOD_TEST_COHORT=0` restores singleton links; `=1` also forces sibling widening below the normal threshold. A lone eligible member or assembly conflict can fall back to singleton execution. Widening can increase work for small edits. [Cohort policy and fallback](https://github.com/anomalyco/blood/blob/v0.0.25/compiler/drive/test_run/exec/cohort.blood#L3-L42)
- **Engine choice.** Cases that stay interpreted avoid native emission. Auto permits a VM-to-native switch for eligible cacheable, non-process tests with default case spans. Tape and fiber tests require the VM (`blood guide testing`). Compare forced engines only on mutually supported tests; record actual engine, refusals and case counts. [Routing](https://github.com/anomalyco/blood/blob/v0.0.25/compiler/drive/test_run/exec/core.blood#L281-L288)
- **Objects and verdicts.** LLVM test shards persist in `$db/k2-objects` on normal writable runs. Frozen runs use scratch shared within the invocation; cold runs disable this cache. An eligible remembered pass can bypass link inputs altogether. `BLOOD_NO_VERDICT_CACHE=1` reruns and refreshes passes; explicit seeds change verdict eligibility. Use independent writable store copies for comparisons. [Object cache](https://github.com/anomalyco/blood/blob/v0.0.25/compiler/drive/test_run/exec/core.blood#L591-L598) · [Verdict policy](https://github.com/anomalyco/blood/blob/v0.0.25/compiler/drive/test_run/verdicts.blood#L1-L45) · [Link bypass](https://github.com/anomalyco/blood/blob/v0.0.25/compiler/drive/test_run/exec/run.blood#L468-L470)

## Proposed Platelet experiment

Start with two files in the [compositor core](../../src/compositor/core/core.blood#L3-L8). Example diagnostic runs using the pinned CLI (`blood --help-all`, `blood guide testing`):

```sh
set -- src/compositor/core/pool_tests.blood src/compositor/core/setup_tests.blood
BLOOD_NO_VERDICT_CACHE=1 blood --self-profile test --slowest 20 "$@"
BLOOD_NO_VERDICT_CACHE=1 blood --self-profile-trace core.json test "$@"
```

1. Compare one combined invocation with two sequential file invocations on equivalent stores. Repeat with cohorts unset, `0` and `1`, holding the engine fixed. Verify identical executed cases. If Auto stays on VM, use a native-compatible subset to measure link sharing.
2. Compare Auto, `--engine vm` and `--engine native` with default cohorts. Separate checkout and planning, emission, linking, launch and execution where the trace permits. Count images and singleton fallbacks; instrument missing boundaries upstream if necessary. `--slowest` alone cannot attribute setup time.
3. If repeated links dominate, keep related files together and split only measured outliers. If emission dominates, compare persistent object reuse after a leaf edit and a shared `Core` edit. If execution dominates, prioritize the slowest cases. Validate the winner across all 4,545 tests with [unprofiled paired measurements](10-measurement.md), reporting warm verdict reuse separately.