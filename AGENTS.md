# Platelet

Linux Wayland desktop in Blood. Start with the affected `package.blood`, operation and tests. For compositor decisions, follow the [Core guide](src/compositor/core/AGENTS.md).

- Before coding, read [coding standards](CODING_STANDARDS.md) and [invariants](docs/invariants.md). Use the [glossary](GLOSSARY.md) and add missing desktop terms.
- Follow the [Wayfinder brief](https://github.com/drsh4dow/platelet/issues/117) and confirmed decisions. Leave open questions open.
- Load the `blood` skill when available. If `.version` is missing or differs from the pin, [check the skill](docs/upgrading.md#blood-skill).
- Express invariants near the code. Enforce deterministic project rules with lints or checks. Reserve concise local `AGENTS.md` files for guidance that requires judgment.
- Exercise production code in simulation or an isolated live session. Verify the outcome at the actual receiver, including a negative case. Never test only mocks.
- For UI changes, run `unslop-ui` and attach screenshots of the rendered UI inline in the PR.
- Check for concurrent edits. After each edit run [`tools/verdict`](docs/workflow.md#finish) in the same folder, about a minute. Before you finish run it in a new one. Report any gaps. Keep operational evidence in the PR.
