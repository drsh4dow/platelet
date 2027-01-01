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

[tools/toolkit](../tools/toolkit/prepare) holds the patches to Blood’s `ui` for Files and Settings and the pinned wgpu-native. The installer builds both from its copy; everything else, purity included, sees the unpatched `ui`. Justify each retained patch at every upgrade. Try each without it first. Remove it at the first release that has the fix, and run its test against the unmodified `ui`. Their owner is whoever maintains [the frame of both apps](../src/apps/frame).

| Patch | Upstream | Test that fails without it |
| --- | --- | --- |
| `package` | Not reported: names our manifest and wgpu-native | `tools/toolkit/prepare`, then a build of both apps |
| `window` | Not reported | [tools/rune/presses](../tools/rune/presses), with a real window |
| `text_input_state` | [blood#174](https://github.com/anomalyco/blood/issues/174) | [tools/rune/engine](../tools/rune/engine), with a real input method |
| `private_field` | Not reported | None yet. Look for `set_content_type(192, 8)` in `WAYLAND_DEBUG=client` at a password field |
| `shortcut_keys` | Not reported | None yet. Record a shortcut in Settings that the desktop has already |
| `screens_driver` | Not reported: starts only the driver of the screen's card | None yet. Compare cold starts on a computer with two cards |
| `fallback_fonts` | Not reported | [tools/rune/letters](../tools/rune/letters), or names in most scripts are rows of boxes |
| `early_fonts` | Not reported: finds the fonts while the graphics card starts | None yet. Compare warm starts |
| `unchanged_picture` | Not reported | [tools/rune/still](../tools/rune/still), with a real window |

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
