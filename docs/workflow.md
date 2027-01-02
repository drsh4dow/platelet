# Working on Platelet

From the root on Linux with Git, Clang and [pinned Blood](upgrading.md#two-workspaces), run `blood pkg fetch`. Then run `tools/toolkit/prepare NEW_FOLDER` once: it also fetches wgpu-native, which the check below builds with and has no network to get. Remove that folder again. Use one writer per store. Set `out` to a private directory outside the checkout for binaries and logs.

For custom caches or [tools/terminal](../tools/terminal), set `BLOOD_PKG_CACHE` to an absolute external directory. Purity ignores `BLOOD_CACHE_DIR` and `XDG_CACHE_HOME`; the terminal script can default to a rejected in-tree path.

## Test the change

Find the owner with `blood map src/shell/shell` or `blood show --callers core.Core.turn`. Iterate with `blood test PATH`. Inspect `--list`: a source file normally reaches sibling tests and one-hop callers. Use `--all-reaching` for indirect callers. See `blood guide testing`.

- Assert observable results against an independent expectation: recipients, order, bytes, pixels or absent effects. Wait for a condition with a deadline. Keep failing inputs and replay data.
- For fixes, show the intended failure before and a pass after. For state-machine proofs, trust and resource boundaries, and verification tools, retain executable negative controls. A planted fault must trip the intended check.
- Prove state-machine safety and liveness with `verify`. Require `.Proved`. Cover refusals, idle steps, failures and recovery. Test scheduling and device assumptions live. Compare production transitions and ordered effects with the [model](../src/compositor/core/sim/flood_tests.blood).
- Bound exploration before allocation. Confirm hash matches by exact state equality. Check restored successors against fresh runs. Validate reductions on complete small cases, including progress and counterexamples.

## Finish

One [command](../tools/verdict) runs every mandatory offline check. Keep its folder in memory: it takes up to 14 GB, and a restart empties it.

```sh
tools/verdict /dev/shm/platelet-check --base "$(git merge-base main HEAD)"
```

- **A new folder: from nothing**, at most about 7.5 minutes on a quiet machine, and 12 beside two other builds. Everything runs. Do this once per checkout, before you finish and after changes to manifests, assets, locks or scripts.
- **The same folder again: your edit**, under a minute for an app or the bar and at most about 85 seconds for Core, or up to twice that beside other builds. It compares with the last run that passed there, runs every test that the changed sources can reach, and builds and inspects what they can change. The other tests keep their result. The report names each.
- An edit never runs 33 long Core walks. It says how many are waiting. Before a merge they need a pass from nothing: use a new folder.
- A failed run changes nothing: fix it and run again. `verdict.json` in the folder has the reasons. The logs are beside it. The next run moves them to `failed` there, with the sources and the records of the days, and keeps the last three. On a crowded machine add `--limit 1800`: after 900 s a run stops and fails.
- Two of the simulated days are chosen by the source, so a new edit can meet an old fault. The log gives the seed to repeat it.
- After changing the command itself, run `tools/test-verdict`. A test that reads sources as text belongs in `READERS`.

It runs in a box without network, session, displays or devices, and one run at a time per folder. An edit while it runs makes it fail. At the end it names the tests that need a real program and the tool that runs each: they return at once here and prove nothing. It also names tests that the base has and the checkout doesn't. While you work, `blood test PATH` is quicker. Limit new Markdown to concise, scoped `AGENTS.md` files. The [check](../tools/check-markdown) compares with the base commit; exercise it with `tools/test-markdown`.

| Change | Also check |
| --- | --- |
| Native code or dependencies | Inspect shipping binaries. |
| ABI, concurrency, arithmetic limits, performance or budgets | `blood test --release` on affected cases |
| Shared contracts, compiler or uncertain reach | A check from nothing. Compare inventory, skips, refusals and results. |
| Generated inputs or tools | [Regenerate](#generated-files) and test consumers. |
| Proofs, workers, drivers or performance | Run relevant controls, [regression](#bench) and [measurements](#measurement). |
| Docs only | Verify links, anchors, renamed references and changed commands. |

Review `git status --short`, new files and `git diff --check`. Report commands, modes, results and unverified behavior.

## Bench

Build once: `blood build bench.main --dev -o "$out/bench"`. `tools/verdict` already includes the pinned proofs and the `foot` session, but no comparison with an earlier build.

- `"$out/bench" verify full` permits cached passes. Use `verify fresh` to execute every test.
- `"$out/bench" regression` runs pinned proofs and a GPU-free `foot` session in development mode. See [prerequisites](../tools/terminal) except Vulkan. The [session](../tools/bench/regression.blood) checks allocating turns only during typing and idle. It misses buffer copies. Input-to-socket timing ends before display.

## Diagnostics and shipping

Build the optional [diagnostics runner](../src/compositor/diagnostics/main.blood) separately. Inspect scripts before running them: they can launch commands.

```sh
blood build diagnostics.main -o "$out/diagnostics"
printf '%s\n' 'monitor DP-1 320x240@60' 'limit 3s' 'until still' \
  'expect DP-1.frames = 1' > "$out/idle.txt"
"$out/diagnostics" --headless "$out/idle.txt" --gpu none
```

Expecting zero must fail with the observed count and exit 1. Use the runner for [record and replay](../src/compositor/diagnostics/simulate/offline.blood), [previews](../src/compositor/diagnostics/preview.blood) and [fault injection](../src/compositor/diagnostics/usage.blood). The installed desktop keeps its live probe and refuses diagnostic commands and test flags.

Run `blood run purity.main` to check the [shipping dependencies](../tools/purity/shipping.blood) and development binaries. Run [tools/test-shipping](../tools/test-shipping) for scripted input, refused presentations, [replay and changed traces](../src/compositor/diagnostics/replay_test.sh), CLI refusals and a private release installation. `tools/test-shipping --stage STAGE` reruns just the payload checks and negative controls on a private copy. Its login check needs Bubblewrap with user namespaces. [tools/test-unlock](../tools/test-unlock) types passwords at the real password program, with rules of its own. [tools/test-lock](../tools/test-lock) goes from lock to unlock with the real desktop, lock screen, password program and PAM. [tools/login/trial.sh](../tools/login/trial.sh) logs in, sleeps, changes terminals and signs out under a real systemd, in a virtual machine. [tools/login/battery.sh](../tools/login/battery.sh) drains, charges and removes batteries under the real UPower in the same machine. [tools/login/password.sh](../tools/login/password.sh) has an app ask for the admin password there, with the real polkit and its agents.

Use [tools/check-shipping](../tools/check-shipping) `STAGE [INSTALLED_ROOT]` on a trusted dedicated `DESTDIR` tree. It inspects activation registrations and binaries and invokes the desktop. Supply a second root to compare an installation with the stage from the same build. Unrelated system files are allowed outside the private helper directory. A copied tree exercises the comparison only; verify the installed system separately.

## Xwayland process lifetime

Run [tools/test-x11](../tools/test-x11) from the root (`--release` for optimized code). It needs Bubblewrap with user namespaces, Sway, Mesa, Xwayland, setpriv, Python 3, libX11, libXtst and xprop. Use the wrapper: it creates private process, network, IPC and `/tmp` namespaces, starts a software-only Wayland display and enables the [live case](../src/compositor/platelet/xclient_tests.blood). Ordinary `blood test` skips that case.

The test fails descriptor inheritance, interrupts two starts and checks descriptor counts and child disappearance before reusing the same listener. The [desktop launcher](../src/compositor/platelet/xwayland.blood) then starts Xwayland. An unchanged `xprop` must read a marked root property by interactive selection after an XTEST click. The server must exit with status zero after its last client leaves. A readable pidfd alone cannot establish reaping, so the test checks that the kernel no longer finds the child.

This exercises the production process primitives with Sway and a minimal X11 manager. Platelet's scripted runner, physical input, GPU presentation and the full desktop session are outside this check. Run the [Keeper proof](../src/compositor/platelet/keeper_proof_tests.blood) separately for retry and shutdown decisions.

## Generated files

Edit inputs. Compare outputs, check for obsolete files and repeat for stability.

- Wayland: [standalone generator](upgrading.md#two-workspaces). X11: `blood run x11gen.main -- --check`. Omit `-- --check` to write, then recheck.
- Keyboard: `blood run keymap.main` [checks text and modifiers](../tools/keymap/main.blood).
- Shaders: `blood run shaders.main` writes files. Compare bytes in a disposable checkout with the intended `glslc`. To run `scene.comp` without a GPU, use Mesa's lavapipe. SwiftShader looks up `textures[i]` with the index of an idle lane, even where no lane reads a texture, and can crash.
- Unicode: verify the [input digest](../licenses/unicode/ORIGIN), then compare `blood run letters.main -- composed UnicodeData.txt` stdout with [the table](../src/shell/widgets/text/composed.blood).

## Measurement

Justify optimizations with comparable before/after runs (`blood guide perf`). Hold workload, hardware, display settings and build mode constant. Record revisions, sample counts, spread, tails and failures.

- For each [hot path](invariants.md#hot-paths), warm up, then wrap the operation in a private test function with `@budget(max_heap_allocs: 0, max_buffer_copies: 0)`. Assert [completed work](../src/compositor/core/sim/steady_tests.blood) on each thread. Plant an allocation or copy to check the counter. Measure arenas, native allocations and GPU transfers separately.
- Stall a live peer or fill its queue. Show the critical thread returns and serves other work before the peer resumes.
- On a shipping build, `platelet probe --json` checks routes off screen. **Only with explicit permission:** `platelet probe --seconds N --json` takes over the display. Inspect [refresh and driver evidence](../src/compositor/platelet/findings.blood).
- On real screens, compare with Hyprland and Quickshell in alternating pairs. Keep each run as `docked/NAME/run.json` or `undocked/NAME/run.json`, in the [form](../tools/bench/physical.blood) that `"$out/bench" physical FOLDER` judges. It compares finished pairs of the same work, in which each desktop goes first about as often, and applies the gaming margins with 99% intervals after 8, 16 and 24 pairs and the limits for answers at p95. Each requirement stands alone. Missing, noisy, mismatched or cut-short evidence is `UNVERIFIED`, and a desktop that ended by itself is `FAIL`.
- Take its times from the kernel's input event to the kernel's page flip (`wp_presentation`), never from a socket. They leave out what the monitor needs. Docked, the charger hides idle power, and the NVIDIA card never sleeps because it drives two monitors.
