# Workspace selection

[Decision D1](https://github.com/drsh4dow/platelet/issues/166#issuecomment-8168698886)
and [numbering A4](https://github.com/drsh4dow/platelet/issues/166#issuecomment-8168697493).
Core owns lifetimes. The [private protocol](../tools/protogen/xml/platelet/platelet-shell-v1.xml)
and the [widget service](../src/shell/widgets/services/desktop.blood) ship together.

- Core binds a nonzero lifetime before publishing. A guest retains its home
  address for layout. Its current number and output may change. A vacated
  slot gets a fresh lifetime when reused. Zero cannot be selected.
- Begin with a complete batch on a fresh inherited connection. Apply space
  and window changes by lifetime and window ID respectively. Forget by
  lifetime. Commit at Done, then acknowledge. While awaiting the exact
  serial Core coalesces changes and retains the last published picture.
  Its existing one-second deadline uses the compositor's monotonic clock.
- Capture a lifetime when choosing a workspace. Desktop.show returns None
  on local refusal or a connection-local request number when queued.
  There is one outstanding selection. Desk.selection reports Core's
  result. A commit means Core selected the requested group; a later
  action can supersede it before publication or presentation.
- Core checks ownership, publication, lock, pause and the current binding.
  A numbered shortcut resolves the current slot at execution. Connection
  loss cancels outstanding work. A replacement starts from a new snapshot
  and never replays selections.

## Guest placement

On display loss, Core visits occupied groups in home-number order, appends
after the highest used number and fills gaps from the left when 10 is taken.
A shown empty slot stays available to its user while another slot is free.
When all ten slots have windows, additional groups remain selectable by
lifetime. Freeing a slot promotes a waiting guest without changing its
lifetime. A selected guest can be empty. Leaving it empty retires its
lifetime. A later occupant of that slot has no claim on the former home.
The [source amendment](https://github.com/drsh4dow/platelet/issues/123#issuecomment-8163532483)
distinguishes a surviving group from a new workspace reusing its number.

Space flag 4 means the home monitor is absent. Flag 32 marks overflow.
The number of an overflow group is its home label. Sort numbered slots
first and overflow by home and label. Join windows by lifetime: a label
alone can match both a shortcut and an overflow group. The shell publishes
the change to both lists at Done. On reconnect Core matches the physical
monitor using its reported identity, independent of elapsed time. Layout
and current membership stay at the home address throughout.

## Executable examples

- [Numbering](../src/compositor/core/desk/guests_tests.blood): fill gaps,
  select each overflow lifetime and reject a retired guest.
- [Monitor changes](../src/compositor/core/sim/workspaces_tests.blood):
  edit group 3, move one window out and return on another connector after
  65 seconds of simulated time.

- [Core simulation](../src/compositor/core/sim/private_tests.blood): keep
  a snapshot unacknowledged across unplug. Select the old vacant slot
  and the moved group. Observe the result words, actual focused client
  and current output before checking the next batch.
- [Shell subscription](../src/shell/shell/desktop_tests.blood): observe
  old facts until Done and reject a gap in the serials.
- [Live adapter](../src/shell/shell/live_tests.blood): use a local socket
  pair and generated messages. Observe acceptance, saturation, refusal,
  reuse and confirmation separately from visible state.
- [Bar](../src/shell/widgets/features/bar/bar_tests.blood): swap numbers
  or retire the keyboard target before Enter.

These examples use simulated displays and clients. They do not qualify
physical unplug, session upgrades, frame presentation or reference timing.
