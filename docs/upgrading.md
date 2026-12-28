# Upgrading Blood

Pin the exact [latest published stable release](https://github.com/anomalyco/blood/releases/latest). `blood update --check` can lag publication. Keep upgrades separate from unrelated edits.

## Two workspaces

[Install Blood](https://github.com/anomalyco/blood#readme) and use `blood toolchain install X.Y.Z` for a missing pin. Set `version` to the [root toolchain](../workspace.blood) without `v`. The [standalone generator](../tools/protogen/workspace.blood) has its own lock and currently lacks a pin. Until pinned, select the root version for every standalone command:

```sh
blood --version && blood pkg fetch && (
  cd tools/protogen || exit 1
  export BLOOD_TOOLCHAIN="${version:?set version to the root pin}"
  blood --version && blood pkg fetch && blood run protogen.main -- --check
)
```

## Migration

1. Start in a clean checkout. Record the old pin, locks and test inventory. Read **every intervening [release](https://github.com/anomalyco/blood/releases)** oldest first, including corrections, migration notes and API diffs.
2. Follow the target compiler’s `blood guide upgrading` in both workspaces. Preview updates and rewrites. Use `--allow-dirty` only for reviewed migration edits. Inspect both locks for source, digest and grant changes. Verify all `.Blood` commits against the release tag, including transitive entries.
3. Pin both workspaces. Remove overrides and verify `blood --version` in each. Check the skill below.
4. Run [final checks](workflow.md#finish), including fresh workspace tests, standalone checks and tests, generator comparisons, purity and builds of [installed programs](../install.sh). Recheck affected workloads and release currency.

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
