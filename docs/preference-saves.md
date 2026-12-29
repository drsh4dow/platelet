# Saving desktop preferences

[Session contract](../src/shared/settings/preferences.blood) · [Owner](../src/compositor/platelet/preference_owner.blood) · [File transaction](../src/compositor/platelet/preferences.blood)

To try the two optional physical bindings, add these entries to the existing
`[keys]` table in `platelet.toml`:

```toml
F5 = "toggle-favor-games"
F6 = "toggle-animations"
```

Core checks the binding and forwards the effective value via `PreferenceKeys`.
No default key changes. A control socket request cannot invoke these bindings.
A draft supplies the last observed explicit value to `settings.Preferences.save`,
or `.None` for an absent key. A physical toggle compares the effective value,
including the default when the key is absent.

The desktop session owns a single coordinator outside the shell supervisor.
Admission reserves one outstanding request per key. Cancel before dispatch;
after dispatch wait for the matching reply. Read `status(key)` on reconnect
without replay. `snapshot()` reads the favor-games outcome.

- **Attempted** is the most recent admitted session request number for this key.
- **Saved** advances only on verified publication. The candidate must reparse
  to the previous effective settings with just the requested change.
- **Applied** tracks Core's settings version across all keys. External edits
  advance it independently. A save can still be awaiting the watcher or Core.

## Files and recovery

Each worker prepares its own exclusive `.next` sibling. A slow read or sync
leaves the other worker and Core free. Workers compete for one exclusive
`platelet.toml.recovery` name before publication. If occupied, the worker
returns uncertain and leaves it intact. Recheck before retrying. There is no
automatic retry, rollback or queue behind a stalled publication.

A first save creates missing directories and installs a closed copy by
no-replace rename. An existing ordinary file keeps its POSIX
permission bits. A symlink at the final component or a multiply linked file
is refused. Atomic exchange puts the displaced file at the recovery name.
A Linux read lease there checks for open writers before unlink. If the lease
fails, the previous file remains reachable, including subsequent appends
through previously open descriptors. Compare the live and recovery files
before choosing which to retain. A crash can also leave a partial candidate.

This requires filesystem support for hard links, exchange and read leases.
It does not preserve ACLs, extended attributes or ownership, guarantee
directory durability across power loss, or protect against interference
with the parent directory itself.

## Executable evidence

- [Parser cases](../src/shared/settings/preferences_tests.blood) compare exact
  bytes for comments, quoted keys, BOM, CRLF and edits to both flags.
- [Contract cases](../src/compositor/platelet/preferences_tests.blood) use
  memory and host filesystems for cancellation, saturation, stale replies
  and conflicts. A simulated seat sends F5 through Core while a second
  worker has an unanswered order. The active writer and watcher are real;
  the receiver supplies the adoption acknowledgement.
- [Supervisor cases](../src/compositor/platelet/supervision_tests.blood)
  use actual private connection replacement with simulated child exits
  and check that a dispatched request survives without a second order.
- [File races](../src/compositor/platelet/preference_races_tests.blood)
  cover competing editors, mode, symlinks, cleanup and an open appender.
  The full-disk case requires a disposable two-page tmpfs named by
  `PLATELET_PREFERENCE_TMPFS`, containing `platelet.toml` with exactly
  `favor-games = true` and a 4096-byte zero file named `filler`. It removes
  the filler to test recovery. Without that fixture the test checks recovery from an occupied candidate.

These tests do not drive a graphical shell or measure physical display
deadlines. Draft reconciliation belongs to [#177](https://github.com/drsh4dow/platelet/issues/177).
