# Opening files and choosing a terminal

Decision support for [#142](https://github.com/drsh4dow/platelet/issues/142). Source review only. No simulation, live client or hardware run. [First-release scope](https://github.com/drsh4dow/platelet/issues/122) requires a replaceable terminal and allows a missing viewer.

**Settled:** Follow Linux fallback for missing handlers. Offer category changes in both Files and Settings. Open ready files immediately, grouped by app. Use one qualified terminal for the shortcut, Open Terminal Here and `Terminal=true`.

## Defaults and exceptions

**Direct evidence.** [MIME Apps](https://specifications.freedesktop.org/mime-apps-spec/latest/) checks ordered desktop IDs and configuration precedence, then preferred associations, before repeating for less-specific types. [Hidden entries](https://specifications.freedesktop.org/desktop-entry/latest/recognized-keys.html) count as deleted; `NoDisplay` can still handle files. [GLib last-used writes](https://github.com/GNOME/glib/blob/3bf410cbd8575c6f6d166c21e06151f4712d45dd/gio/gdesktopappinfo.c#L4675-L4741) can reorder fallback associations.

[Finder](https://support.apple.com/guide/mac-help/mh35597/mac) separates Open With from Change All. [Windows](https://support.microsoft.com/en-us/windows/apps/change-default-apps-in-windows) exposes individual types and protocols by app. [GNOME](https://github.com/GNOME/gnome-control-center/blob/main/panels/applications/cc-default-apps-row.c#L121-L159) expands filters across supported types; [Plasma](https://github.com/KDE/plasma-workspace/blob/master/kcms/componentchooser/componentchooser.cpp#L103-L155) writes supported category members. Both can replace individual choices. [MIME inheritance](https://specifications.freedesktop.org/shared-mime-info-spec/latest-single/) crosses families: SVG is also XML.

**Recommendation.** Share one resolver and writer. Open With starts as a one-time action with zero association writes. Offer separate permanent actions for one exact type or a named category, with the same preview in both apps.

- Start with curated images, audio and video lists. Keep plain text and PDF individual. Intersect canonical types with declared support; collapse aliases. Exclude schemes, directories, executables and generic binary data. Show names and counts. Apply a snapshot; future formats require another choice.
- Protect user defaults, including missing handlers and external edits, unless they still match a recorded previous category write. Protect unknown provenance. An individual choice clears category ownership even if the app stays the same. Allow explicit inclusion of named exceptions. Respect removals.
- Write only approved keys in the user’s `mimeapps.list`, retaining fallback IDs and unrelated entries. Recheck for concurrent edits, replace atomically and resolve again. Report shadowed or failed changes by type. Reset removes only the selected override. Ordinary fallback leaves preferences intact.

## Mixed selections and recovery

**Direct evidence.** [Nautilus](https://github.com/GNOME/nautilus/blob/main/src/nautilus-mime-actions.c#L891-L936) groups files by default app. [Dolphin’s KIO](https://github.com/KDE/kio/blob/master/src/widgets/kfileitemactions.cpp#L679-L754), [Thunar](https://github.com/xfce-mirror/thunar/blob/master/thunar/thunar-file.c#L4772-L4875) and [Nemo](https://github.com/linuxmint/nemo/blob/master/src/nemo-mime-actions.c#L567-L600) intersect handlers. [GIO](https://docs.gtk.org/gio/method.AppInfo.launch_uris.html) cannot guarantee startup; [D-Bus](https://dbus.freedesktop.org/doc/api/html/group__DBusConnection.html) can synthesize a timeout locally.

**Recommendation.** Open preserves selection order within each ready group. Collect unresolved items into one review by type. Open With waits for a choice: show common handlers first, then an explicit subset action even when no common app exists. “Open 3 PNGs in Viewer” leaves two PDFs selected. Show skipped names before dispatch. Cancel leaves pending files untouched.

| Observed state | Response |
| --- | --- |
| Missing or ineligible saved handler before Open | Continue Linux lookup. If exhausted, offer a chooser or explain the missing handler. Show effective fallback and repair in Settings. |
| Explicit choice vanished, invalid entry, denied access or confirmed spawn failure | Identify app, items and cause. Retry or choose another app for failed items only. Never substitute for an explicit choice. |
| Dispatch accepted | Record as sent. Window count and focus cannot establish which documents opened. |
| Timeout, disconnect or ambiguous partial batch | Mark affected items unconfirmed. Never replay automatically, including via another route or after restart. Warn of duplicates before manual retry. |

## File identity and delivery

**Direct evidence.** [Linux paths](https://man7.org/linux/man-pages/man7/pathname.7.html) carry bytes; [display conversion](https://docs.gtk.org/glib/func.filename_display_name.html) can lose information. [RFC 8089 §4](https://www.rfc-editor.org/rfc/rfc8089#section-4) discusses encoding differences. [Unix GLib](https://github.com/GNOME/glib/blob/main/glib/gconvert.c#L1343-L1767) can round-trip `%FF`; other clients may reject it.

**Recommendation.** Keep original bytes separate from escaped, distinguishable labels. Parse installed [Exec](https://specifications.freedesktop.org/desktop-entry/latest/exec-variables.html) once into literal arguments. Use absolute paths for `%f/%F`. For `%u/%U` prefer exact local paths where supported, otherwise percent-encode original bytes once per path segment (`0xFF` → `%FF`, literal `%FF` → `%25FF`). Preserve `/`. Use one invocation per item for lowercase fields and separate arguments within bounded batches for uppercase. Never reconstruct names from labels, add a shell or invent missing file arguments.

Use [D-Bus Open](https://specifications.freedesktop.org/desktop-entry/latest/dbus.html) with URI arrays for bus-activatable apps, Activate for plain launcher starts. Where the [OpenURI portal](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.OpenURI.html) applies, use OpenFile with a descriptor for local files. If no lossless route exists, explain and offer a compatible alternative.

## One terminal for all three actions

**Direct evidence.** [Platelet’s PATH search](../../src/compositor/platelet/actions.blood) checks executables. Draft [Terminal1](https://specifications.freedesktop.org/terminal-intent/latest/) carries byte arrays for arguments and working directory; [intentapps.list](https://specifications.freedesktop.org/intent-apps/latest/) selects implementations. [xdg-terminal-exec](https://github.com/Vladimir-csp/xdg-terminal-exec) is a separate proposal with ordered preferences and fallback exclusions.

**Recommendation.** Save a desktop ID in Settings with a “Follow system” option. Resolve an explicit Platelet choice first, then user Terminal1 and xdg-terminal-exec preferences, system preferences and a stable tested fallback list. Honor exclusions. Use only qualified versions and invocation methods. Show the effective terminal and source. If missing before launch, use the next qualified one visibly, retain the preference and offer repair. If none qualifies, explain how to install or select one. Never try a second terminal after dispatch.

Trial [foot](https://codeberg.org/dnkl/foot/src/branch/master/doc/foot.1.scd) first (direct command and `-D`, existing [Platelet exercise](../../src/compositor/headless/scripts/terminal.txt)), then [GNOME Terminal](https://github.com/GNOME/gnome-terminal/blob/master/src/terminal.cc) (`--` and byte-array arguments) and [kitty](https://sw.kovidgoyal.net/kitty/invocation/) (check session overrides). [bterm](https://github.com/anomalyco/blood/blob/a32e09aa2251ea4b6508dac260d5becd4f2c07ac/apps/bterm/args.blood#L485-L519) can trial an interactive shell and `--dir`, but `--cmd` runs a shell string. Require upstream literal argv support before qualification.

## Proposed release gate

Require **one passing terminal per supported setup**, all three actions on the same version. Record versions, configuration and outcomes. Test cold and already running. Keep uncovered candidates unqualified.

1. Use isolated XDG fixtures for precedence, removals, reinstalls, exception conflicts, cancellation and mixed subsets. Inject a lost reply after receipt and a failure midway through a group. Assert recipients, bytes, order, counts and unchanged preferences.
2. In real Platelet, use the shortcut to launch an interactive shell in home, type immediately, use Open Terminal Here in the current directory and run a `Terminal=true` probe with `Path`. Compare child cwd and length-delimited argv independently, including empty arguments, quotes, spaces, `$`, `;`, leading dashes, newlines and invalid UTF-8. Check missing directories, replacement and no terminal installed.
3. Verify distinct document contents in [GNOME Text Editor](https://github.com/GNOME/gnome-text-editor/blob/main/src/editor-application.c) via D-Bus and [Okular](https://github.com/KDE/okular/blob/master/autotests/mainshelltest.cpp) via Exec. Include an image viewer and [Flatpak forwarding](https://github.com/flatpak/flatpak/blob/main/tests/test-run.sh) where supported. Test colliding display names, literal `%`, `#` and denied access. Require exact delivery or explicit refusal for unsupported inputs.

Block on wrong recipients, altered arguments, silent omissions, duplicate dispatch, overwritten exceptions or missing required evidence. Keep deterministic checks inside [#130’s automated limits](https://github.com/drsh4dow/platelet/issues/130); distinguish real-client qualification from physical measurements.

**Indirect evidence.** [Default-effect studies](https://doi.org/10.1017/bpp.2018.43) find substantial variation; [choice-overload studies](https://doi.org/10.1016/j.jcps.2014.08.002) implicate task complexity. They support testing explicit scope and filtering without establishing an ideal list size. [Xerox PARC CSL-83-7 §3.1](https://bitsavers.trailing-edge.com/pdf/xerox/parc/techReports/CSL-83-7_Implementing_Remote_Procedure_Calls.pdf) and [Amazon’s retry guidance](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/) explain lost replies and deduplication. Desktop launchers cannot assume recipients deduplicate retries. The exception rules, subset flow and release threshold are product judgments.
