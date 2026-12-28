# What a local MCP bridge can verify

**OpenCode and Pi can both launch a bridge. Neither documents proof of the launching application’s identity.** A persistent credential can identify an approved integration only as long as other processes cannot use it.

[Question #152](https://github.com/drsh4dow/platelet/issues/152) · [Decision pending in #134](https://github.com/drsh4dow/platelet/issues/134) · Documentation and source inspection only.

## Built-in support

The [stdio client](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio.md) launches a subprocess and exchanges messages on stdin and stdout. [MCP authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/index.md) recommends environment credentials for stdio; its OAuth flow targets HTTP. The [classic handshake](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle.md) carries `initialize.params.clientInfo`. In [2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/index.md), `io.modelcontextprotocol/clientInfo` is optional per-request metadata. Treat both as self-reported display labels.

- **OpenCode V2** [starts a local command](https://opencode.ai/docs/mcp-servers#local) with `environment` added to its inherited environment. Its [session ID](https://opencode.ai/docs/mcp-servers#context) can be absent and is for correlation only. [Connection pooling](https://opencode.ai/docs/mcp-servers#shared-connections) can span directories. By default it [tries `server/discover` first](https://opencode.ai/docs/mcp-servers#protocol-version); fallback to `initialize` can start another process.
- **Pi 1.12.0** [supports stdio directly](https://github.com/earendil-works/pi/blob/d5c6ac060b2949b62a0ff274da7e27fb10ed0cbb/packages/coding-agent/docs/mcp.md#L62-L84) with `command`, `args`, `cwd` and `env`. Its [client identifies itself](https://github.com/earendil-works/pi/blob/d5c6ac060b2949b62a0ff274da7e27fb10ed0cbb/packages/coding-agent/src/extensions/mcp/runtime.ts#L395-L403) as `pi` plus version. It [tries `initialize` first](https://github.com/earendil-works/pi/blob/d5c6ac060b2949b62a0ff274da7e27fb10ed0cbb/packages/coding-agent/docs/mcp.md#L97-L112) and may relaunch for discovery. A connection check alone can start the server.

## What Platelet would have to add

One option for #134: expose only stdio to the harness and a private Unix socket to the bridge. This gives a website no HTTP endpoint. On Linux, [SO_PEERCRED](https://man7.org/linux/man-pages/man7/unix.7.html) gives the desktop the connecting **bridge’s** PID, UID and GID at connect time. It says nothing about the harness behind the bridge.

1. Start pairing explicitly from the desktop. Let the user name the integration and approve its scope. Never grant access on discovery or process launch.
2. Issue a separate random credential for each approval. Pass it to that integration’s bridge through the harness’s environment configuration. Keep the grant and verifier in Platelet across restarts. Require the credential on each new connection before exposing desktop state. Revoking one grant should close its connections and reject reconnects while leaving other grants usable.
3. Test the boundary: matching UID and copied client metadata alone must fail. A copied valid bearer credential would succeed. [Owner-only file permissions](https://man7.org/linux/man-pages/man7/inode.7.html) distinguish users, so a `0600` credential file alone cannot isolate programs sharing a UID. If #134 requires resistance to hostile same-account software, it still needs an independently enforced isolation boundary and a trusted way to deliver the credential inside it.
