# Session controls (#186)

- A1/A2: the default bar's battery control opens the power menu. Without a battery it shows a power symbol and Power. Sign out opens a confirmation within the same panel; pressing the original row again cancels. Removing the battery module from a custom bar removes this entry point.
- E6: the inherited shell connection requests a session action using its last acknowledged serial. The desktop owns the lock, display checks and authentication. No new password transport, shell rendering path or external command. The standalone suspend command still refuses.
- F2: production Core and simulated displays, password service, private clients and login manager. No real sleep, sign-out, PAM or physical display test. Independent review, an eight-hour combined run, laptop timing and hardware qualification remain separate.

## Offscreen UI review

Rendered the production bar and menu with Liberation Sans at 1920 and 360 logical pixels (100%) and 900 (150%), including the battery reading and its absence. GNOME groups session actions under the system menu; Cinnamon keeps Lock and Log Out together in its menu. Platelet keeps these in its existing power menu. No live session.

| Check | Result | Evidence |
| --- | --- | --- |
| Decorative borders | Pass | Plain rows; the shared keyboard focus outline and tab occur only on the current target. |
| Extra copy | Pass | Lock, Suspend, Sign out… and battery time when available. |
| Nested dialogs | Pass | One menu changes contents for confirmation. |
| Plain language | Pass | Confirmation names the consequence: closing all apps. |
| Removable controls | Pass | Each action distinct; Cancel keeps the session open. |
| Routine badges | Pass | No action badges; battery time is a reading. |
| Geometry | Pass | Same row positions and menu height before and during confirmation. |
| Row activation | Simulated | Click near both edges and on text, keyboard Home/End/Enter; no secondary targets. |
| Product comparisons | Source | GNOME Help, “Log out, power off or switch users”; Cinnamon menu applet source. |
| Loading | N/A | Session actions are local and synchronous to display. |

## Contract and evidence

The shell sends one of three actions over its private desktop object. Core checks ownership, the last acknowledged serial and lock state. Lock invalidates the old serial even when the shell has a snapshot outstanding. Sign out uses the existing session exit path.

Suspend waits up to ten awake seconds for all outputs to have presented a frame, for windows and outstanding reads to clear and for cursor removal. A new output must flip before it counts. A reported but untracked output prevents suspend; exhausting the eight refusal slots disables suspend for that run. Refusal or expiration leaves the desktop locked. Seat queues a noninteractive login manager call only with a sleep watch and delay grant. The call has no automatic retry. A missing reply can leave Seat unavailable until renewed. Authentication restarts after return, or after ten awake seconds without sleep news. An external sleep can still exceed a delay inhibitor.

- [Core simulation](../src/compositor/core/sim/private_tests.blood): zero suspend calls with one flip withheld, then exactly one. Both monitors displayed the compositor cover. A replacement shell and reconnected monitor stayed locked; stale success failed and current success restored access. Refusal, timeout, stale sign-out and fresh sign-out exercised separately.
- [Seat](../src/compositor/seat/sleep_tests.blood): a socket peer decoded the noninteractive Suspend call and refused it. [Shell](../src/shell/shell/live_tests.blood): checked the encoded request bytes and suppression on lock.
- Generator comparison and 18 standalone tests passed. Affected development tests passed, including 145 after integration with Xwayland startup and history controls. An earlier release selection passed 29 tests. Check and purity passed during development; final lint gave advice in the integrated alarm and navigation files. Shipping binaries built; a GPU-free idle script reported one frame and its zero-frame control failed. The isolated shell exited on a missing compositor.
- Two full runs after restoring the pinned proof fixture had 4,581 tests and zero refusals. One failed the Painter re-exec test with a lock descriptor inherited; closing that descriptor fixed it. The other timed out on four Core proofs and failed a dependency check. Those proofs passed in the first run; the dependency check passed on targeted rerun. No single clean full run or live interaction trial.
