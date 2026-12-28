# Compositor decisions

Start at [Core.turn](core.blood). Run `blood test src/compositor/core/sim/flood_tests.blood` for fairness and wakeups.

- **State:** `Core.settle_parts` propagates derived state, `Core.point` orders focus, `Core.show` handles frames. Settling twice must change and send nothing. Update [Core.stirs and Core.restore_reserves](sim/calm_tests.blood), including private state purity misses. Run [session tests](sim/session_tests.blood) and check the triggering turn and a no-op.
- **Services:** exercise refusal and late replies. Check `Core.wake` after a full batch and after draining.
- **Protocols:** edit [handlers](protocols/), route through [Apps](apps/apps.blood) and [Descriptors](protocols/descriptors.blood). [Regenerate](../../../docs/workflow.md#generated-files) `dispatch.blood` when handlers change.
- **Display lifetime:** run [reader proofs](frame/readers_proof_tests.blood) for reused storage, output removal and late clears.
