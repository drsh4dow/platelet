# Platelet

Linux Wayland desktop in Blood. Start with the affected `package.blood`, operation and tests. For compositor decisions, follow the [Core guide](src/compositor/core/AGENTS.md).

- Before coding, read [coding standards](CODING_STANDARDS.md) and [invariants](docs/invariants.md). Use the [glossary](GLOSSARY.md) and add missing desktop terms.
- Follow the [Wayfinder brief](https://github.com/drsh4dow/platelet/issues/117) and confirmed decisions. Leave open questions open.
- Load the `blood` skill when available. If `.version` is missing or differs from the pin, [check the skill](docs/upgrading.md#blood-skill).
- Check for concurrent edits. Run the [checks for your change](docs/workflow.md#finish) and report any gaps.
