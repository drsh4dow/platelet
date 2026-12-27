# Can Platelet verify an edit in eight seconds?

**Target: 7.9 seconds.** Track time to a trustworthy answer on an edit separately from time to execute the entire suite. The clearest opportunity is to reuse valid results on small edits. A cold run also requires changes to the cost of individual proofs.

## Run it

Build the timing tool once from the workspace root. Use an output directory outside the checkout so it cannot affect discovery.

```sh
mkdir -p "$HOME/.cache/platelet"
bench="$HOME/.cache/platelet/bench"
blood build bench.main --dev -o "$bench"
"$bench" verify edit src/compositor/core/sim/flood_tests.blood
"$bench" verify full
"$bench" verify fresh
```

`edit` accepts explicit Blood files. It measures a selection and makes no claim about other files. `full` selects the workspace and allows Blood to reuse valid passes. `fresh` selects the workspace and forces execution; it can still reuse compiler objects. Each command reports the child wall time and status, streams Blood's counts, failures and slowest tests, and returns a nonzero status on failure. All three use a 120 s default per test. The three largest timed window proofs specify 420 s each. The release proof gate keeps its own 30 s limit.

## First complete run on Blood 0.0.25

`bench verify fresh` executed all 4,563 tests in **494.135 s**. All passed, with no skips or refusals. The inventory retained all 4,560 earlier tests and added two loader checks and a DRM mode round trip. The separate release selection executed all 187 proofs within their original limits, with verdict reuse disabled.

The earlier timings below include 17 failures. Four timed window proofs stopped at the old 10,000-state guard. The completed walks check exact state, transition and refusal counts, with a separate 65,536-row guard for timed walks. The largest reached 50,338 states. The three longest runs took 251.7 s without room, 216.1 s through trouble and 132.9 s through hiding. Use this complete run as the baseline for future speed comparisons.

## First optimization: sustained load

The [fixture](../../src/compositor/core/sim/flood_tests.blood) now [reserves retirement space](../../src/compositor/core/apps/flood_tests.blood) once before joining all 65 peers. Joining still uses the real application code. Idle and refused actions reuse a pristine desktop, and every real turn invalidates it before mutation. A regression test compares observations, saved state and ordered events with a freshly built desktop across finite, empty and flooded states. The original proof, weak fairness law, planted fault and zero-allocation/zero-copy turn budget still run.

| `every ready peer` (native, verdict reuse disabled) | Test time | Command wall time |
|---|---:|---:|
| Original, first run | 141.028 s | 151.547 s |
| Optimized, first run | 0.759 s | 12.983 s |
| Original, repeat | 102.824 s | 104.617 s |
| Optimized, repeat | 0.458 s | 1.570 s |

Command: `BLOOD_NO_VERDICT_CACHE=1 blood test -k 'every ready peer' --timeout 600 --slowest 1`. These isolated workspace copies had different compiler cache histories and shared the host with other work. Even the faster original test divided by the slower optimized test is about 135×. The repeated command improved about 67×. Two observations per version support further measurement, not a general speedup guarantee.

To isolate the causes, a separate fixture-reuse-only run took 43.512 s for the proof. Reservation alone took 2.206 s. In a development probe creating 30 peer rosters, one reservation cut time from 582 ms to 1.52 ms and cumulative allocated bytes from 4.65 GB to 1.67 GB. Those are total allocation requests across the loop, not resident memory.

## Workspace results after the change

`bench verify fresh` took **356.449 s**. Blood executed all 4,551 tests: 4,534 passed, 17 failed, zero timed out and zero were refused or skipped. The 17 failing names all occurred in the original 0.0.25 run. The sustained-load timeout and two purity failures cleared. The ratio of the two wall times is about 2.2×, with different contention, compiler cache state and six additional tests. This is not a controlled estimate of the patch's speedup.

The remaining failures include stale benchmark input hashes, model counts, allocation budgets, GPU buffer assertions and input and simulation behavior. No proof pins, budgets, expected counts or timeouts in existing tests were relaxed. The slowest individual cases were the window proof (53.815 s), timed hiding (52.771 s) and drawing ahead with concurrent lock and terminal changes (50.339 s). These ran concurrently; their times cannot be added to estimate wall time saved.

The unchanged `bench verify full` run took **321.863 s**. It reused 1,239 passes and ran 3,312 tests, producing the same 17 failures. Reusing 27% of the results reduced observed wall time by just under 10%; the expensive simulations still ran. Both timings include competing work on the same machine.

## Splitting independent window proofs

The slowest passing case above called six independent `worlds(one_window(), …).proves_all(…)` proofs in sequence. Giving each its own test lets the runner schedule them independently and report which scenario fails. All 65 assertion lines in [the file](../../src/compositor/core/sim/windows_proof_tests.blood) were identical in the same order before and after. The file grew from 10 to 15 cases. Each scenario now has its own timeout, so these measurements do not establish compliance with a single aggregate deadline.

With verdict reuse disabled and a 120 s per-test timeout, file wall times in order were **51.24 s original, 29.16 s split, 22.25 s split, 33.66 s original**. All four runs passed. The split used more CPU time in the second pair. Under full-suite contention, other tests may already occupy the available cores. The workspace measurement above precedes this split.

## Original baseline

On an Intel i7-13620H (10 physical cores, 16 logical CPUs), Blood 0.0.25 at the start of the migration ran `blood test --timeout 120` in a fresh workspace copy in about 790 s, including setup. Other builds and comparisons shared the machine. Of 4,545 tests, 4,525 passed, 19 failed and one timed out. This is a planning number from one unsuccessful run. It does not establish the cost of a successful run, a distribution, or the sum of CPU seconds. The copy lacked Git metadata, which matters to the benchmark checks.

One sustained-load test hit 120 s. Even at zero overhead that observed wait alone exceeds the entire target by 15×. Check its isolated time and distinguish contention from intrinsic work before sizing any worker pool.

A small local experiment shows what fast feedback looks like. In an isolated copy of `tools/protogen` with its standalone lockfile, after checking and building, three consecutive `time blood test --slowest 2` runs took **2.445, 1.038 and 0.784 s**. All 18 passed each time. The first executed 18; each repeat executed four and reused 14 verdicts. This is an unchanged generator package, not a full workspace or edit benchmark.

## A fault caught in 1.81 seconds

In an isolated workspace copy with an existing store, I ran `blood test src/compositor/core/pool_tests.blood --slowest 2`. I temporarily changed the missing-key fallback in the test helper [Pool.reads](../../src/compositor/core/pool_tests.blood#L6) from `"nothing"` to `"wrong"`, then restored the file byte for byte.

| Run | Wall time | Executed | Reused | Result |
|---|---:|---:|---:|---|
| Initial file selection | 1.569 s | 6 | 0 | 6 passed |
| Unchanged | 0.071 s | 0 | 6 | 6 passed |
| Broken helper | 1.813 s | 1 | 5 | Expected assertion failed on line 13 |
| Restored | 1.431 s | 0 | 6 | 6 passed |
| Unchanged | 0.074 s | 0 | 6 | 6 passed |

This demonstrates dependency invalidation within one selected file. It does not establish that the file covers every consumer of a production change. For comparison, running `blood test tools/protogen --slowest 2` from the workspace took 3.240, 3.466 and 3.242 s. The latter two reused the same 14 passes as the standalone runs. The unchanged wall times show why counting cache hits alone can mislead.

## Combined optimization review

All six changes below are in the same checkout. Blood 0.0.25 ran the workspace with `blood test --timeout 120 --slowest 20`, first with `BLOOD_NO_VERDICT_CACHE=1`, then with that variable unset.

| Selection | Earlier recorded run | Combined run | Executed | Reused |
|---|---:|---:|---:|---:|
| Workspace, forced execution | 356.449 s | 306.407 s | 4,560 | 0 |
| Workspace, reuse allowed | 321.863 s | 300.073 s | 3,286 | 1,274 |

Both combined runs returned failure: **4,543 passed and 17 failed**, with the same failing names and diagnostics as before (ignoring line offsets). No skips, refusals or timeouts. The earlier measurements preceded the window split and had different host contention. The observed 14% and 7% wall-time reductions include these differences. The inventory immediately before this batch contained 4,556 tests and 4,633 cases. Afterward it contained 4,560 tests and 4,637 cases: one scenario split in two and three new regression tests.

| Change | Review point |
|---|---|
| [Turn replay](../../src/compositor/core/sim/turn_replay_tests.blood) | Retain up to two buffer pools. Compare values before reuse and restore capacity. A stale-generation test exercises rejection. Cumulative allocation requests fell from 281.5 to 43.9 GB in an instrumented proof; timing was inconclusive. |
| [Maze keys](../../src/compositor/core/sim/maze_tests.blood) | Intern exact pieces after canonicalization. Reassembly preserves the key, including order and reservations. A targeted run used 178 MiB peak RSS versus 279 MiB; elapsed time varied. |
| [Frame answers](../../src/compositor/core/frame/output_tests.blood) | Restore the desktop and outgoing scratch bytes after each action. Compare against a fresh copy for both lock states, including stale replies. The integrated six-test selection passed; its main proof took 8.08 s. |
| [Outline tests](../../src/shell/widgets/text/fonts_tests.blood) | Fail immediately on unexpected image decoding. Real image tests keep their decoder. The workspace reused 35 additional passes. |
| [Frozen displays](../../src/compositor/platelet/seed_tests.blood) | Schedule delivery modes separately. Each exercised 59,763 turns and 210 ordered pairs. Both also passed with replay seed 42. Each mode now has its own timeout. |
| [Purity queries](../../tools/purity/references.blood) | Request only main signatures when all manifest entries use that convention, retaining the whole dependency graph. Fall back to all signatures for other entry points. The targeted map comparison retained 838 edges and 14 mains while shrinking output from 4.24 MB to 97 KB. |

The fresh run's longest proof still took 72 s. The cache does little for repeated execution of these long simulations. Keep timing changes separate from test failures when deciding what to optimize next.

## First workspace experiment

1. Use a Git checkout with initialized dependencies. Capture the test inventory, toolchain, machine load and failing cases. Keep the timeout and all other policy inputs identical. Save logs outside the checkout. Use a single writer per store.
2. Compare a forced execution, a warm repeat, a leaf edit and a shared-core edit. Measure both the first relevant failure and final verdict. Repeat with ordinary edits sampled from history. Record how many tests executed, were reused, or were omitted. A failure, timeout, missing test or incomplete proof cannot count as a fast pass.
3. Run the complete reference selection independently on the same revision. Compare actual failures and the injected bugs each model is supposed to catch. Escalate to the full run on uncertainty. Keep the release builds, checks and lint as separate measured gates.

```sh
blood --version
blood test --list
time env BLOOD_TEST_PROFILE=1 BLOOD_NO_VERDICT_CACHE=1 blood test --timeout 120 --slowest 30
time env BLOOD_TEST_PROFILE=1 blood test --timeout 120 --slowest 30
```

Use separate experiments for fixed-seed replay and cache eligibility. A custom seed can change Blood's reuse policy. See [the measurement protocol](10-measurement.md).

## Which changes to try, in order

| Priority | Experiment | Evidence to keep |
|---|---|---|
| 1. Fast local feedback | Keep the writable store, use default engine and verdict reuse, and target the relevant file during development. Use reverse dependencies conservatively for broader changes. | [Blood cache](01-cache.md) · [Safe selection](02-selection.md). On unknown dependencies or changes to the toolchain, generators or external inputs, run the full selection. |
| 2. Longest test | Profile [the sustained-load fixture](07-hotspots.md) in isolation. Rebuilding 65 peers reserves 20.31 MiB of object capacity per finite nonempty restore. Count actual allocations, bytes touched, restores and turns. Try retaining a pristine fixture across proven read-only attempts. | Compare fresh and reused successors, outputs, rotations, refused offers, idle behavior, fair progress, allocation budgets and the planted bug. Capacity alone does not measure time. |
| 3. Compilation and tooling | Profile [native cohorts and VM routing](05-compiler.md). Measure [purity subprocesses](09-tooling.md) separately from the test suite. Reuse immutable artifacts only across identical build inputs. | Record actual engines, link counts, peak memory, workspace identity, manifest coverage and compiler answers. |
| 4. Exact model checking | Replace string formatting and reparsing with [typed, exact state keys](04-state.md) in one windows model. Compare ordered edges and witnesses against the current explorer. | Require equality after hash collisions, preserved refusals and unchanged negative controls. Only then investigate [incremental certificates](08-incremental-proofs.md) or [partial-order reduction](03-por.md) for suitable models. |
| 5. Parallel execution | Use measured durations to [balance independent batches](06-scheduling.md). Start with two isolated workers; increase only while wall time falls and memory permits. | Match the full inventory, serialize exclusive devices, and retain every failure. A 790 s concurrent wall time cannot be used as a single-worker CPU budget. |

**Decision rule:** if a mandatory case still exceeds the budget, improve that case or divide it into independently checkable obligations. Adding workers elsewhere cannot solve that bottleneck. If unchanged workspace overhead alone exceeds the budget, focus on compiler and tooling reuse first. Publish separate numbers for a selected test, an incremental full selection, and an uncached full execution. No experiment here demonstrates a 100× full-suite speedup.
