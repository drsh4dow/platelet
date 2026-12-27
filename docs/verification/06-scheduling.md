# Scheduling Platelet’s 4,545 tests

**790 s → 7.9 s requires 100× throughput.** These are supplied wall times and a target; no timings were collected here. First determine how much time workers can actually divide.

## Capacity limits

Let S be unavoidable serial time, W the sum of independent batch times on one reference worker, B the longest batch, and P the number of equivalent concurrent workers. Even with free dispatch, completion takes at least **S + max(W/P, B)** when setup and finalization cannot overlap execution. An exclusive device also imposes a floor equal to its total occupancy. See [Amdahl on serial work](https://doi.org/10.1145/1465482.1465560) and [Graham on multiprocessor scheduling](https://doi.org/10.1137/0117039).

- If W = 790 s and S = 0, 32, 64 and 128 workers need at least 24.69, 12.34 and 6.17 s respectively. At 128, only 1.73 s remains for imbalance and overhead. Even 100 workers miss if every test takes exactly 790/4,545 s: one worker needs 46 tests (8.00 s).
- If 2 s of 790 s is serial, at least ⌈788/5.9⌉ = 134 workers are needed and every batch must fit in 5.9 s. At 1% serial time the target is unreachable with finite workers. If the baseline already runs concurrently, measure W separately before sizing the pool.

## Proposed scheduler

1. **Inventory once.** Blood 0.0.25 (`blood test --help`, vintage `#e480e909`) exposes `--list`, `-k`, `--exact`, tags and multiple targets, with no advertised shard or job-count flag. Use an external coordinator. Freeze the revision, toolchain, engine, flags and seeds. Compare each shard’s resolved list with the full manifest before accepting a partition; target expansion can create overlap.
2. **Pack by duration.** Start with file or fixture groups to amortize startup. Sort by decreasing historical runtime and assign each to the least-loaded eligible worker ([Graham’s LPT rule](https://doi.org/10.1137/0117039)). For 6, 5, 3, 2 s on two workers, adjacent pairs take 11 s; 6+2 and 5+3 finish in 8 s. Split persistent outliers where isolation permits. Estimates, differing hosts and fixture constraints invalidate the classical identical-worker guarantee.
3. **Adapt across hosts.** Keep workers warm and let them request remaining batches, longest first, as [Cypress Cloud](https://docs.cypress.io/cloud/features/smart-orchestration/parallelization) does for specs. For preassigned queues, steal only unstarted groups from busy workers ([pytest-xdist](https://pytest-xdist.readthedocs.io/en/stable/distribution.html)). Record attempts separately; reject missing, duplicate final or failed results. Preserve failures across retries.
4. **Isolate state.** Give each worker a private store snapshot (`--db DIR`), writable scratch, home, runtime directory and Wayland socket. Keep cooperating clients together: [Platelet’s launcher](../../src/compositor/headless/programs.blood#L162) sets their environment and [editor handoff](../../src/compositor/headless/scripts/editor-handoff.txt) uses shared marker files. Lease exclusive devices individually. Cap concurrency by measured memory, CPU and device pressure.

## Decision gate

Use Blood’s `BLOOD_TEST_PROFILE=1` and `--slowest N` to distinguish setup from execution. Compare verdict reuse with `BLOOD_NO_VERDICT_CACHE=1` separately; compare cohorting on/off (`BLOOD_TEST_COHORT=1/0`) before shrinking batches. Track end-to-end p95 including queueing, snapshot transfer, repeated compilation and result merging. If the measured floor exceeds 7.9 s, reduce serial work or split the limiting batch before adding hosts.
