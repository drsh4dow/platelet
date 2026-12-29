# Local MCP pairing

[Decision D2](https://github.com/drsh4dow/platelet/issues/166#issuecomment-8168698886)
and [ticket #238](https://github.com/drsh4dow/platelet/issues/238).
The [shell](../../shell/shell/main.blood) provides [Session](session.blood)
for the life of its event loop. Give it an absolute file path inside the account's
private, trusted state directory, outside projects. The caller owns account
selection and directory security. Never accept the path from the bridge.
Keep file operations and the session mutex off compositor threads.

## Trust and calls

The label identifies the configured pairing. Anyone with the bearer can
act as that integration, including its agents, projects and plugins.
Neither the executable nor the process behind the bridge is verified.
Unix account permissions cannot isolate processes sharing an account.

Pass only the [service](contract.blood) needed by each caller:

* Settings calls `Setup.issue` with a unique display name, then installs the
  returned 256-bit random bearer as `PLATELET_MCP_TOKEN` in that server's
  private user-level configuration. Never put it in arguments, projects,
  output, unrelated child environments or traces. Revoke if installation fails.
  The session stores only a SHA-256 verifier, name and approval bit in a
  mode 0600 atomic replacement. The pinned Blood crypto is unaudited.
* The in-process [Stdio adapter](stdio.blood) models one linear transport.
  Initialization and listing use `.Discovery`. Only `.Use` attempts
  authentication. Bind each connection to its private session channel.
  Never expose Setup or Consent to MCP. Close on EOF, cancellation or
  link loss, including while awaiting consent.
* The trusted shell reads `Consent.pending()` on a request or head change.
  Show the configured name and full-access question with **Deny** and **Allow**. Answer with the
  exact displayed connection. Dismissal means deny. Cancel outstanding
  prompts on lock or loss of the trusted surface. A late or out-of-order
  answer returns false. No timer grants access.
* Only `.Connected` passes pairing. Recheck at execution and delivery
  alongside lock, disconnect and other desktop restrictions. On approval
  wake the waiting request. On denial, close or revocation discard pending
  work. These synchronous calls provide no scheduler or transport.
* `Setup.revoke` removes all matching connections and the verifier.
  A replacement requires a new credential and fresh consent. A failed
  write disables the session; report failure, since a prior approval can
  still exist on disk. Recover by reopening after storage repair. A second
  owner cannot open the same account concurrently.

Thirty-two pairings allow the five named clients plus manual integrations.
The separate 64-connection ceiling allows two simultaneous peers per slot
at full occupancy, shared across integrations. Only one pending request per
integration can enter the FIFO. A full table refuses new arrivals. Closing
a peer frees its place. Random login identity and never-reused serials bind
answers to the original request.

## Evidence and remaining work

Run `blood test src/shared/pairing` and `blood test --release src/shared/pairing`.
Both ran ten tests successfully. [Session examples](session_tests.blood)
exercise the same login, isolation, revocation, ordering, cancellation and
capacity cases with deterministic memory providers and with OS randomness
and temporary files. Before the storage checks, a second owner and a
world-readable copy each authenticated a previously approved bearer.
Both negative controls now require denial. [Bridge example](stdio_tests.blood)
uses an isolated environment and checks cancellation before approval.

## Shell and stdio

The [shell entry point](../../shell/shell/main.blood) accepts three modes:

* `--pair NAME` asks the running shell to issue a credential. It writes
  `$XDG_STATE_HOME/platelet-pairings/NAME.token` (default state root:
  `$HOME/.local/state`) with mode 0600. Setup alone leaves consent pending
  until first use. A configuration adapter should read this file directly.
* `--mcp` speaks line-delimited JSON-RPC over stdin and stdout. Configure
  the credential in this server's private user-level environment.
  The [bridge](../../shell/shell/mcp.blood) handles initialization and
  discovery locally. Call `desktop_access` to request or recheck access.
  The only successful result is a connected status. No desktop data or
  control actions are exposed by this tool.
* `--revoke NAME` removes the verifier and closes matching connections.
  A subsequent enrollment gets a new bearer and asks again.

The [Unix socket owner](../../shell/shell/access_hub.blood) accepts at
most eight peers per turn under a mode 0700 runtime directory. The
management commands require an independent random capability from a
private runtime file. Possession of a pairing alone cannot issue or
revoke credentials. As with the pairing itself, processes able to read
that file can exercise its authority. Frame length is limited to 128
bytes, initial authentication to five seconds and pending consent to
two minutes. Each new stream must authenticate. The bridge caps MCP
lines at 64 KiB. Its calls are serialized.

The [consent panel](../../shell/shell/access.blood) uses the existing
shell overlay. Deny is initially selected. Tab or arrow keys change the
selection, Enter or Space activates it, and Escape dismisses it.
A pointer press and release must hit the same button. A frame callback
must precede approval. This provides no proof of uninterrupted visibility.
The [panel and live socket tests](../../shell/shell/access_tests.blood)
cover ordering, cancellation, lock and retirement.

## Boundaries

The session currently resides in the shell process. Restart and lock close
the bridge streams. The approval record survives. Persistence runs on the
shell loop and a slow filesystem can delay the shell. Settings registration,
retaining live sessions outside the shell, restriction handling and Core
execution checks require the downstream owners. No real harness account,
physical display or privileged desktop session was used.
