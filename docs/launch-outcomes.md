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
A replacement manager announces its connection before results. The surviving
session marks outstanding groups unconfirmed and reports a gap. A manual
retry is a fresh request and can duplicate the first. No automatic retries or
on-disk launch journal. The manager and session run in the compositor process;
loss of that process ends the login session.

## Executable examples

- [Session](../src/compositor/core/sim/launcher_start_tests.blood): replace
  the shell during a pending launch, replace the manager at capacity, inject a
  late success and drain one slot. Count calls and read private protocol bytes.
- [Shell](../src/shell/shell/launcher_delivery_tests.blood): consume events
  and inspect acknowledgment bytes and the duplicate warning.
- [Manager](../src/compositor/platelet/groups_tests.blood): read one
  StartTransientUnit from a private Unix socket, disconnect without replying,
  try the same group again and check for another connection.
- [Contract](../src/compositor/platelet/launch_contract_tests.blood):
  run the same queue, rejection and drain sequence with an unreachable bus
  and a simulated manager.
- [Proof](../src/compositor/core/services/outcomes_proof_tests.blood):
  compare reservation transitions with a one-request model under eventual
  timeout, publication and acknowledgment. Dropping the row on restart must
  break refinement.

The socket peer is a fixture. These checks do not qualify a real session
manager, application delivery, a physical display or the combined desktop.
