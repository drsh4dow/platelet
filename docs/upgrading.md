# Upgrading Blood

Pin the exact [latest published stable release](https://github.com/anomalyco/blood/releases/latest). `blood update --check` can lag publication. Keep upgrades separate from unrelated edits.

## Two workspaces

[Install Blood](https://github.com/anomalyco/blood#readme) and use `blood toolchain install X.Y.Z` for a missing pin. Set `version` to the [root toolchain](../workspace.blood) without `v`. The [standalone generator](../tools/protogen/workspace.blood) has its own lock and the same pin. Use one dependency owner and change both pairs together. From the root, set `out` to a private absolute directory outside this worktree. Blood gives each workspace its own store in one cache:

```sh
unset BLOOD_TOOLCHAIN
export BLOOD_CACHE_DIR="${out:?}/cache" BLOOD_PKG_CACHE="$out/packages"
blood --version && blood pkg fetch && (
  cd tools/protogen || exit 1
  blood --version && blood pkg fetch && blood run protogen.main -- --check
)
```

## Migration

1. Start in a clean checkout. Record the old pin, locks and test inventory. Read **every intervening [release](https://github.com/anomalyco/blood/releases)** oldest first, including corrections, migration notes and API diffs.
2. Follow the target compiler’s `blood guide upgrading` in both workspaces. Preview updates and rewrites. Use `--allow-dirty` only for reviewed migration edits. Inspect both locks for source, digest and grant changes. Verify all `.Blood` commits against the release tag, including transitive entries.
3. Pin both workspaces. Remove overrides and verify `blood --version` in each. Check the skill below.
4. Run [final checks](workflow.md#finish), including fresh workspace tests, standalone checks and tests, generator comparisons, purity and builds of [installed programs](../install.sh). Recheck affected workloads and release currency.

## Review and release

In the upgrade PR explain each migration, the alternatives in upstream Blood and the observed results, including a failing control. Link [native allowance evidence](../CODING_STANDARDS.md#dependencies). Have affected owners review their changes and a maintainer accept the upgrade. Recheck the latest stable tag at handoff. If an upstream regression blocks migration, report the smallest reproducer with the exact pin, command and expected and observed results. Keep main on its working pin and hold release until current stable passes.

[tools/toolkit](../tools/toolkit/prepare) holds the patches to Blood’s `ui` for Files and Settings and the pinned wgpu-native. The installer builds both from its copy; everything else, purity included, sees the unpatched `ui`. Track each temporary app library patch with a reproducible diff against the pin, owner, upstream link, regression test and cleanup reminder. [tools/rune/engine](../tools/rune/engine) is the test for `text_input_state.patch`, with a real input method. [tools/rune/letters](../tools/rune/letters) is the test for `fallback_fonts.patch`, without which names in Chinese, Arabic, Hindi and most other scripts are rows of boxes. Justify each retained patch at every upgrade. Remove it at the first release containing the fix and rerun the test against unmodified upstream.

## Blood skill

Compare the loaded directory (`skill`) with the verified release’s `share/skill`. Git sources lack generated signatures and can carry stale version text.

```sh
(
  bundle="$HOME/.blood/toolchains/v${version:?}/share/skill"
  test "$(cat "$bundle/.version")" = "$version" &&
    test -s "$bundle/std.sig" && test -s "$bundle/pkg.sig" &&
    test -s "$bundle/SKILL.md" || { echo "Invalid skill bundle" >&2; exit 2; }
  diff -qr --no-dereference "$bundle/" "${skill:?set the loaded skill directory}/"
)
```

Exit 1 means differences; higher means error. Compare with the previous bundle to identify local edits. Treat unknown differences as local. For symlinks, update the owning configuration.

With permission, back up the installation outside skill discovery. Stage and verify the complete bundle including dotfiles. Preserve customizations unless explicitly approved for removal. Replace the directory as a unit. In a fresh session verify the loaded path, version and contents. Restore the backup on failure.
