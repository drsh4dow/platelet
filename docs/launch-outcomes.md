# Launch recovery

[#173](https://github.com/drsh4dow/platelet/issues/173) implements the launch
portion of [D1](https://github.com/drsh4dow/platelet/issues/166#issuecomment-8168698886)
and the delivery rules in [B2](https://github.com/drsh4dow/platelet/issues/166#issuecomment-8168698031).

## Contract

[Programs](../src/compositor/core/services/programs.blood) accepts a literal
invocation and its [group](../src/compositor/core/services/outcomes.blood).
The session reserves space before submitting a command. Request and group
numbers start at one and increase in lexicographic order. A group identifies
one dispatch. Its item mask uses selection order, low bit first; a plain start
uses zero. No argument, path or command is retained in the outcome.

There are eight reservations, matching the live manager's eight connections.
A failed reservation returns Busy without handing off any arguments. Cancel
before handing off by abandoning the selection. After handoff, losing the
caller cannot cancel the dispatch. The manager owns its copy of the command,
lists queued work for immediate wakeup, and gives each call ten seconds.
Successful job completion means sent. A missing answer after dispatch means
unconfirmed. No reply can change a terminal outcome.

The [private launcher protocol](../tools/protogen/xml/platelet/platelet-launcher-v1.xml)
publishes in reservation order. Rebinding republishes all pending and
unacknowledged rows. Acknowledging a published final frees that reservation.
The shell acknowledges warnings only after the notification queue admits
them. If the queue or sender is full it retains up to eight warnings and the
latest gap. Dismissal or a one-second rate-limit wake retries admission.
Repeated reports of the same gap do not produce another notification.

A broken launch transport retires the dispatch coordinator. The old owner
refuses more work while independent calls finish or reach their deadline.
The replacement preserves the request watermark and app registry, drains
known results, then announces the new connection. The surviving session
marks outstanding groups unconfirmed and reports a gap. A manual
retry is a fresh request and can duplicate the first. No automatic retries or
on-disk launch journal. The manager and session run in the compositor process;
loss of that process ends the login session.

## Executable examples

- [Session](../src/compositor/core/sim/launcher_start_tests.blood): replace
  the shell during a pending launch, replace the manager at capacity, inject a
  late success and drain one slot. Count calls and read private protocol bytes.
- [Shell](../src/shell/shell/launcher_delivery_tests.blood): consume events
  and inspect acknowledgment bytes and the duplicate warning. Fill all four
  sender slots, deliver the same gap twice, then free one slot and check
  for a single warning and acknowledgment.
- [Manager](../src/compositor/platelet/groups_tests.blood): read one
  StartTransientUnit from a private Unix socket, disconnect without replying,
  try the same group again and check for another connection. A separate
  test closes the peer with Core running and checks the ordered pending,
  gap and unconfirmed events at the private shell receiver.
- [Contract](../src/compositor/platelet/launch_contract_tests.blood):
  run the same queue, rejection and drain sequence with an unreachable bus
  and a simulated manager.
- [Proof](../src/compositor/core/services/outcomes_proof_tests.blood):
  compare reservation transitions with a one-request model under eventual
  timeout, publication and acknowledgment. Dropping the row on restart must
  break refinement.

The socket peer is a fixture. These checks do not qualify a real session
manager, application delivery, a physical display or the combined desktop.

## Ticket evidence

On the ticket branch with Blood 0.0.25, the focused development run passed
129 tests and the release subset passed 39. Neither run skipped or refused a
test. The standalone generator comparison and its 18 tests passed. Workspace
check and lint passed; lint advised renaming a shadowed binding in the
acknowledgment handler. The follow-up renames it. Purity inspected 14
development programs. These are ticket results, not combined qualification.

The Unix socket test failed before duplicate rejection: it could queue the
same request after losing the reply. A separate control found that a D-Bus
NoReply error was treated as a definitive refusal. Both cases now leave the
outcome unconfirmed. The simulator observed one dispatch across shell
replacement and refused the ninth start until a final acknowledgment.
