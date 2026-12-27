# Measuring verification latency and fault detection

Platelet’s reported 4,545-test run took 790 s under contention. That single observation sets the arithmetic target (790 / 100 = 7.9 s), but cannot establish typical latency or a 100× improvement. Measure those claims separately.

## Time the developer’s wait

1. Freeze the revision, Blood and compiler versions, machine, CPU quota, worker count, environment, seeds and trial counts. Save the original command and test manifest. Use independent stores for reference and candidate. Record actual executions, reused verdicts and omissions separately.
2. Benchmark four cases separately: fresh store, warm unchanged, warm leaf edit and warm shared compositor edit. Restore equivalent pre-edit snapshots before each sample. Run each case idle and under a documented competing workload; record CPU pressure and throttling. Historical contention may be impossible to reproduce.
3. Start with five reference/candidate pairs per case, randomizing order within each pair to reduce time drift ([Google Benchmark](https://github.com/google/benchmark/blob/main/docs/random_interleaving.md)). Use a monotonic clock from invocation through final verdict and exit, including synchronization, compilation, scheduling and reporting. Keep raw times, exit codes and timeouts. Report median wall time and median paired speedup (reference seconds / candidate seconds). Expand noisy comparisons and give a 95% bootstrap interval resampling whole pairs before claiming 100×.
4. Proposed acceptance: for each advertised workload, collect 100 independent candidate runs and require the 95th fastest to finish successfully within 7.9 s, counting errors and timeouts as misses. Report every failure. Label cached feedback and selective runs explicitly; a full execution claim requires evidence that every expected test actually ran.

Blood examples (see `blood --help-all`): inventory and profile separately from timed runs. Match seed settings on both sides.

```sh
blood test --list
blood test --seed 42
blood --self-profile test --seed 42 --slowest 20
```

Use the profile to locate fixed costs and slow tests. Parallel test durations overlap; their sum cannot establish wall latency.

## Challenge the fast path

Start green. Following [Google’s mutation study](https://research.google/pubs/practical-mutation-testing-at-scale-a-view-from-google), sample small, meaningful production changes across affected subsystems. Include historical regressions ([longitudinal evidence](https://research.google/pubs/long-term-effects-of-mutation-testing)). Freeze the panel before tuning and reserve unseen cases.

- In [viewporter](../../src/compositor/core/protocols/viewporter/viewporter.blood), change `width.raw <= 0` to `width.raw < 0` to admit zero width. In [frame visibility](../../src/compositor/core/frame/visibility.blood), remove the right-hand remainder insertion to lose exposed pixels.
- Apply one edit at a time. Compare a fresh full reference with the candidate starting from a warm green store. Repeat after reverting to catch stale failures. Include an unchanged control and an intentionally false assertion in an existing test to check discovery and failure propagation.
- Record mutant × test outcomes, including skipped and cached IDs. Count a kill only for a reproducible behavioral failure. Separate invalid edits, timeouts, flakes and survivors. Investigate every disagreement; block rollout on any missed reference kill, stale verdict or unexplained failure. Require matching per-test results for full replacements; report selective detection separately.

Passing the panel establishes agreement on those cases only. Keep periodic fresh full-suite comparisons on real edits and add each discrepancy to the regression panel.
