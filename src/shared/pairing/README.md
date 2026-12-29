# Local MCP pairing

[Decision D2](https://github.com/drsh4dow/platelet/issues/166#issuecomment-8168698886)
and [ticket #238](https://github.com/drsh4dow/platelet/issues/238).
The session owner provides [Session](session.blood) once around its
authorization worker. Give it an absolute file path inside the account's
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
  output, child environments or traces. Revoke if installation fails.
  The session stores only a SHA-256 verifier, name and approval bit in a
  mode 0600 atomic replacement. The pinned Blood crypto is unaudited.
* The local bridge owns one linear [Stdio](stdio.blood) per transport.
  Initialization and listing use `.Discovery`. Only `.Use` attempts
  authentication. Bind each connection to its private session channel.
  Never expose Setup or Consent to MCP. Close on EOF, cancellation or
  link loss, including while awaiting consent.
* The trusted shell reads `Consent.pending()` on a request or head change.
  Display `Prompt.question()` with **Deny** and **Allow**. Answer with the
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

No shipping root selects this provider yet. The private bridge transport,
rendered trusted shell surface and wakeups, Settings configuration, and
Core execution checks still need integration. The examples do not establish
MCP client compatibility, actual login behavior, UI behavior, or hardware
results. Keep this path out of shipping roots pending those checks.
