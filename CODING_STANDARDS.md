# Coding standards

Follow `blood guide style` and `blood guide naming` from the pinned compiler.

- Use [desktop terms](GLOSSARY.md). Keep protocol names at the boundary. Make units, coordinate spaces, clocks and output generations explicit where they could be confused.
- Extend the existing owner. Split by responsibility. [Purity](tools/purity/rules.blood) counts the signature, comments and blank lines toward its 70-line production function limit.
- Change internal APIs, callers, tests, generated files and docs together. Delete superseded paths. Preserve client protocol and data contracts.

## Dependencies

Use Blood by default. Check `blood guide std`, `blood guide packages` and published sources first. Prefer reuse when ownership, failure behavior and cost fit. Take reusable gaps upstream with a reproducer against the pin.

Justify native C or external libraries with evidence of better performance, user experience or implementation quality. Account for deployment, maintenance, failure modes and [licensing](licenses/). Get maintainer approval for new native dependencies or broader allowances. Check [trust boundaries](docs/invariants.md#trust-boundaries).
