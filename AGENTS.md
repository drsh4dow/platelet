Platelet is a Wayland desktop environment written in Blood. Start at `src/compositor/core/core.blood`.
Before writing code, read `CODING_STANDARDS.md`, including “Services and layers”. Use the terms in `GLOSSARY.md` and add missing ones there.
Run `blood guide` for language rules, `blood guide std` for typed signatures and `blood guide list` for all topics.

## Specification

Use [issue #1](https://github.com/drsh4dow/platelet/issues/1) and its [acceptance checks](https://github.com/drsh4dow/platelet/issues/1#issuecomment-8108011666). Read §6 for architecture, §9 for milestones and §12 before integration.
Target `drsh4dow/platelet` explicitly: `gh issue view 1 -R drsh4dow/platelet --comments`. Record decisions and defects on #1. Attach results and remaining gaps there or to the milestone review. Archived issues preserve evidence. Closing one gives no acceptance credit.
Keep project documentation to this file, `GLOSSARY.md` and `CODING_STANDARDS.md`. Keep design decisions in the specification.

## Development

Keep one primary implementation. Divide parallel work by responsibility. One owner integrates the changes.
Start with one heavy verification job and independent light work. Apply §12 before increasing concurrency. Require higher throughput without noisy measurements or slower verification tails. Reserve the machine for calibrated measurements.
After edits, run `blood check` and `blood test`. Both read disk changes. Before finishing, run `blood lint` and `blood run purity.main`.
For integration, run all four checks with `BLOOD_NO_VERDICT_CACHE=1` on the same clean revision. Keep the 30-second test limit. Use separate checkouts and Blood stores for deliberate faults and independent verification.
Run the relevant proofs, release simulations and failure controls. Correct every finding before acceptance. Do not use workarounds, weaken proofs or defer findings.
Review material changes independently on the exact integrated revision. Squash or fast-forward verified changes onto `main`. Each milestone requires a reviewed pull request.

Protect the running desktop, applications and recovery path. Installation, login changes and replacement of a personal session require separate approval.
