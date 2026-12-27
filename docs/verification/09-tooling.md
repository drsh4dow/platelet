# 09 · Purity and verification tooling (Blood 0.0.25)

**790 s → 7.9 s requires removing 99% of elapsed time.** Measure the entire gate cold, unchanged and after a one-file edit. These are source findings from the working tree based on `511ab0b9`; timing attribution remains unmeasured.

## Remove repeated work

1. **Share exact dev artifacts.** [Purity discovers entries](../../tools/purity/main.blood#L7-L36), then [builds and scans each serially](../../tools/purity/main.blood#L185-L198). There are 14 tracked `entry:` declarations including [purity itself](../../tools/purity/package.blood#L3). With all 14 and zero other work, serial execution allows 564 ms each. Have the verifier build `platelet.main --dev` once and pass the same immutable artifact to all consumers requesting that build. Preserve ownership checks and [discovery of undeclared mains](../../tools/purity/references.blood#L45-L61). Keep release and instrumented builds separate.
2. **Scan once per file and policy.** Share a path inventory and source bytes across [workspace checks](../../tools/purity/main.blood#L41-L101), [lookups](../../tools/purity/lookups.blood#L65) and [dependency scans](../../tools/purity/dependencies.blood#L143). [Service checks](../../tools/purity/references.blood#L91-L116) reread and rescan per caller: index findings by line and name, then apply prefix and descriptor checks per caller. Parse both locks once and compare manifests once per hash; retain [byte equality per generator copy](../../tools/purity/main.blood#L134-L165) and restrict that exemption to release rules.
3. **Count child processes.** A successful pass with `E` entries and `P` distinct packages in the pure closure issues `E + P + 2` Blood commands. Log wall time, status, bytes and cache hits per command plus discovery, decoding, scanning and ELF time. Use `--self-profile-json` on isolated misses (`blood map -h`). Try two independent package queries at a time, validate in traversal order and compare elapsed time and peak memory. Serialize store writers. `blood guide std` documents nonblocking `std.sys.spawn_io`; drain both streams, enforce deadlines and reap children. For hashing, copy [bench’s multi-file invocation and count check](../../tools/bench/regression_build.blood#L33-L43).

## Preserve three independent checks

- **Map:** keep one `blood --json map --deps --sig --limit 65536 src tools .blood/pkgs`. Blood [defaults to 25 edges and slices the ranked list](https://github.com/anomalyco/blood/blob/v0.0.25/compiler/drive/read/graph_map.blood#L635-L642). Require [zero skipped, nonempty arrays and lengths strictly below the cap](../../tools/purity/references.blood#L21-L26); on saturation raise the bound and retry or fail.
- **Show:** keep all 14 targets in one `blood --json show --callers --kind all …` ([multi-name dispatch](https://github.com/anomalyco/blood/blob/v0.0.25/compiler/drive/read/show.blood#L1471-L1473)). Map omits standard-library edges. Require [every target and exact caller counts](../../tools/purity/references.blood#L63-L89), retaining private and test callers.
- **Packages:** [the walk already deduplicates names](../../tools/purity/dependencies.blood#L44-L87). `blood --json pkg info events` takes one name, [bypasses the store](https://github.com/anomalyco/blood/blob/v0.0.25/compiler/drive/cli.blood#L126-L133) and [rereads members, lock and cache; empty locked deps can fall back to the manifest](https://github.com/anomalyco/blood/blob/v0.0.25/compiler/drive/packages/cli/commands.blood#L723-L743). Cache validated reports across runs. A future upstream batch API could load these inputs once. Preserve unused production dependencies, root identity, grants, capabilities and FFI checks even without a map edge.

## Safe reuse

Use trusted storage and immutable inputs. Include verifier, policy and schema versions, executable and std-store identities, arguments, physical workspace root and relevant environment. Re-enumerate paths including untracked files, additions, removals and symlink targets. [Git status can miss disk changes](../../tools/bench/regression_build.blood#L45-L68).

| Result | Additional key or invalidation |
|---|---|
| Local findings | Logical path + bytes. Recompute cross-file rules when either side changes, e.g. `core.blood` and `calm_tests.blood`. |
| Package closure | Workspace membership, manifests, locks, path dependencies, resolved cache root and installed package presence/content. Recheck workspace grants. |
| Map and show | Package inputs plus complete source snapshot including tests, generated and fetched files, store/branch/slot and synchronized revision. Any source edit expires both: a new caller can live anywhere. If synchronization is uncertain, refresh before querying. |
| Build and ELF | Require proven dependency bytes, entry, profile, target, compiler/linker, flags and native inputs; otherwise invoke Blood. Key [ELF findings](../../tools/purity/libraries.blood#L190-L211) by verified binary digest **and program name** because permissions differ. |

Publish atomically only after successful validation. Reject timeouts, nonzero exits, truncated or malformed output, missing artifacts and changed inputs. Use [strict byte capture](../../tools/bench/regression_build.blood#L56-L68) for machine reports. Never substitute an old pass for a failed refresh.