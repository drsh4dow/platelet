Platelet is a Wayland desktop environment, built as a Blood workspace (`workspace.blood`). Start at `src/compositor/core/core.blood`. Read `CODING_STANDARDS.md` before you write code.
Design in terms of our own services and layers: see "Services and layers" in `CODING_STANDARDS.md`.
Run `blood guide` for syntax/laws, `blood guide std` for typed stdlib signatures, and `blood guide list` for all topics.
Run `blood check` and `blood test` after edits (both auto-sync disk). Before you finish, also run `blood lint` and `blood run purity.main`.
Run `blood run protogen.main` in `tools/protogen/` after you change a Wayland XML file there, or add, rename or remove an `on_`, `bound_` or `gone_` function in `src/compositor/core/protocols/`. It writes `src/shared/wire/wayland/`, the dispatch and the notices in `licenses/`. Never repair `dispatch.blood` by hand: from that folder the tool runs even while the dispatch names a function that is gone. Before you finish, run it with `-- --check`.

## Agent skills

### Issue tracker

Issues and specs live as GitHub issues in `drsh4dow/platelet`, managed with the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default triage labels, each named after its role. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: use the terms in `GLOSSARY.md`, and add missing ones there. This repo has no ADRs. Specs and decisions live in GitHub issues.
