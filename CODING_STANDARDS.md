# Coding standards

Follow `blood guide style` and `blood guide naming` from the pinned compiler.

- Use [desktop terms](GLOSSARY.md). Keep protocol names at the boundary. Make units, coordinate spaces, clocks and output generations explicit where they could be confused.
- Extend the existing owner. Split by responsibility. [Purity](tools/purity/rules.blood) counts the signature, comments and blank lines toward its 70-line production function limit.
- Change internal APIs, callers, tests, generated files and docs together. Delete superseded paths. Preserve client protocol and data contracts.

## Dependencies

Use an existing Linux service, desktop standard or installed app first, such as PipeWire, NetworkManager, portals or the default PDF reader. Write our own only when it is the product itself or the existing one can't meet a stated need, and give that reason in the PR. Keep our apps replaceable through the same standards.

Use Blood by default. Check `blood guide std`, `blood guide packages` and published sources first. Prefer reuse when ownership, failure behavior and cost fit. Take reusable gaps upstream with a reproducer against the pin.

For native C or external libraries, show a concrete gain in user experience, performance, correctness or reliability over the Blood alternative. In the PR explain deployment, maintenance, failure modes and [licensing](licenses/). Get maintainer approval for each new dependency or expanded native allowance. Limit [purity rules](tools/purity/libraries.blood) to the approved program, caller and library. Keep compositor decisions deterministic and in Blood. Live service layers return native results as replayable observations. Check [trust boundaries](docs/invariants.md#trust-boundaries).
