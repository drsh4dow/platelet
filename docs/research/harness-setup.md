# Local MCP setup in Settings

[How can Settings configure local MCP access across five harnesses?](https://github.com/drsh4dow/platelet/issues/153)

All five document user-level stdio registration. **Registration, harness tool
permission and desktop approval are separate.** One-click setup and silent
recovery remain unverified.

## User-level registration

These commands illustrate scope. Replace `…` with the absolute bridge path.
Never pass a bearer value in argv.

| Harness | Named registration and default user configuration | What can change the result |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/mcp/) | `codex mcp add platelet -- …`; `~/.codex/config.toml`, `mcp_servers.platelet.env`. [Removal](https://github.com/openai/codex/blob/main/codex-rs/cli/src/mcp_cmd.rs) targets the global entry under `CODEX_HOME`. | Trusted projects can configure servers. Cached catalogs can defer startup until use. Check server and per-tool approval modes. |
| [Claude Code](https://code.claude.com/docs/en/mcp.md) | `claude mcp add --scope user --transport stdio platelet -- …`; `~/.claude.json`, `mcpServers.platelet.env`. Remove in user scope. | Default local scope is project-specific. Local and project definitions outrank user scope. [Tool rules](https://code.claude.com/docs/en/permissions.md) can gate calls. |
| [Antigravity CLI](https://antigravity.google/docs/mcp/) | `agy mcp add platelet -- …`; `~/.gemini/config/mcp_config.json`, `mcpServers.platelet.env`. `agy mcp remove platelet` removes it. | Add can update an existing name. Unconfigured tools default to Ask. `/mcp` can restart a server. |
| [Pi](https://docs.earendil.com/pi/latest/mcp) | `pi mcp add platelet -- …`; `~/.pi/agent/mcp.json`, `mcpServers.platelet.env`. Omit `--local` for user scope. | Trusted projects can replace or disable entries. `/reload` picks up external edits. Extensions can gate calls. `pi mcp list` connects to every enabled server; avoid it for passive detection. |
| [OpenCode V2](https://opencode.ai/docs/mcp-servers/) | `opencode mcp add platelet --global -- …`; [global config](https://opencode.ai/docs/config/) `~/.config/opencode/opencode.json(c)`, `mcp.servers.platelet` with `type: local`, command array and `environment`. Delete only that entry. | Check project overrides and tool permissions. Expect protocol probes and, by default, separate local connections per directory. |

## Proposed setup contract

Apply [How should Platelet connect and authenticate an approved local agent harness?](https://github.com/drsh4dow/platelet/issues/134#issuecomment-8151329945)
and the [trust boundaries](../invariants.md#trust-boundaries):

- Settings detects the executable and supported version, resolves the actual user
  config and checks for collisions or overrides. Stage the complete named entry
  with a distinct random credential in its child environment map. Require
  owner-only storage outside projects. Preserve other keys, servers and comments;
  refuse unsafe paths, malformed files, concurrent edits or ambiguous ownership.
  Verify the saved result. Named CLI operations alone give no such guarantee.
  Never log credentials or relax harness permission rules automatically.
- The bridge answers startup, probes and [tool discovery](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)
  with static metadata. Only a desktop operation, including a read, can trigger
  the trusted shell prompt after the session service verifies the credential.
  Approve full unlocked access once per account and integration, shared by its
  agents, projects and plugins. The bearer identifies the pairing; any holder
  can use it. Persist verifier and approval; authenticate each reconnect silently.
- Disconnect blocks retries until explicit resume. Revoke in the service first:
  invalidate the credential, end all affected connections, cancel work, release
  inputs and discard late results. Settings can then remove its unchanged entry.
  A stale copy must fail. Pair again with a fresh credential and approval.

## Evidence still required

Run [Does the Files walkthrough work by mouse and keyboard?](https://github.com/drsh4dow/platelet/issues/125#issuecomment-8150237840)
on each real harness. Record version, effective scope, redacted before/after
diffs, file permissions, reload steps and separate harness and shell prompt counts.
Test existing servers, name conflicts, repeated setup, discovery without access,
first use, silent reconnect after login/update, ordinary input, AT-SPI and
covered-window capture. With two integrations active, interrupt a gesture,
retry while disconnected, revoke one and verify the other still works.

Keep automated checks for [What evidence qualifies a desktop build for daily use?](https://github.com/drsh4dow/platelet/issues/130#issuecomment-8150842245)
independent of models and clients. Exercise wrong credentials, stale targets,
persistent global disable, lock during capture and shell restart while locked;
verify no replay or early resume. This note records documentation only.
