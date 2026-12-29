# Shell recovery (#171)

[Decision D1](https://github.com/drsh4dow/platelet/issues/166#issuecomment-8168698886) · [A1](https://github.com/drsh4dow/platelet/issues/166#issuecomment-8168697493) · [E6](https://github.com/drsh4dow/platelet/issues/166#issuecomment-8168699310)

## Contract

[ShellRecovery.current](../src/compositor/core/session/shell_recovery.blood) is a synchronous observation of the current turn. Its one optional result names the live connection, monitor in use and acknowledged serial. It has no queue, pending request, retry or cancellation. Sample again at use. The unlocked headless `query all` reports `shell_ready` when Core can establish all three conditions:

- The current shell acknowledged its complete publication and has no unanswered update. Core allows one outstanding batch and coalesces changes until its acknowledgment. The [receiver](../src/shell/shell/desktop.blood) requires status and a complete settings revision initially. A partial lock closes access immediately.
- The shell has a keyboard, a pointer and an early-key surface, and Core permits handoff.
- The display in use confirmed a frame containing that connection's content after clipping and admission. Each of the four image slots keeps its own connection. A later drawing or another monitor's flip cannot supply the evidence.

A missing flag means recovery is unconfirmed. Lock, pause, loss of input or retirement closes the gate. Recovery alone grants no automation access. The indicator, disconnect controls and other permissions remain separate checks.

The [supervisor](../src/compositor/platelet/supervision.blood) owns one child. It waits for death and retirement before reusing the slot. [Installation](../src/compositor/platelet/installation.blood) keeps the verified shell and authentication executables open across atomic replacements. The running compositor retains lock authority. This depends on Linux procfs and on the installer replacing files by rename. An in-place overwrite is outside that contract.

## Evidence

- [Core simulation](../src/compositor/core/sim/early_keys_tests.blood): replace a shell with an app open, bind the new input handlers, withhold a second display's flip, and acknowledge the new desktop. The app gets the next letter. A fresh launcher invocation redirects subsequent input. The locked recovery case checks that queued input cannot cross the lock.
- [Shell receiver](../src/shell/shell/desktop_tests.blood): an incomplete first publication and duplicate, zero or skipped serials cannot release an acknowledgment or change the published windows. The missing-initial-state test failed on the previous receiver.
- [Linux processes](../src/compositor/platelet/installation_tests.blood): open executable fixtures, rename replacements over both files, and execute the retained pair using the production socket launchers. Exit codes distinguish both roles and releases. Opening the next pair selects the replacements. The [installer test](../src/compositor/platelet/session/install_test.sh) uses a private destination and stand-in builds.
- The focused Blood run passed 117 tests, including shell supervision, frame readers, input, session, wire and manifest tests. The shell package passed 70 tests. These runs do not exercise a system installation, real PAM authentication, physical displays or suspend.

## Logout after an upgrade

The compositor's descriptors disappear before systemd runs its stop hook. The
[unit](../src/compositor/platelet/session/platelet.service) stages its own
mode-0700 cleanup executable under the shared installation lock before starting
the compositor. Systemd keeps the private runtime directory through
`ExecStopPost`, including failed starts and abnormal exits. Preparation first
removes the previous copy and publishes the new one by rename. If preparation
fails there is no fallback to an unrelated installed version. This requires
space for one executable and permission to execute in the user runtime directory.

Before the repair the [isolated fixture](../src/compositor/platelet/session/cleanup_test.sh)
observed v2 cleanup for a v1 session. After the repair the fixture ran the
unit's commands against temporary executables for success, nonzero exit and
signal results. Each selected v1 cleanup and v2 on the next start. It also
checked failure to stage a replacement. All 25 login and installation tests
passed. The fixture substitutes paths and service results; it does not start a
user manager or change the installed desktop.
