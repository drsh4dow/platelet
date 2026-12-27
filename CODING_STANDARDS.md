# Coding standards

## Design

- Write pure Blood. New native dependencies require approval.
- Keep code free of comments. Use names and tests to explain behavior and commit bodies to record important decisions.
- Organize code around responsibilities. When a file exceeds 5,000 estimated tokens (four non-whitespace characters per token), revisit module boundaries. Avoid trimming or splitting files just to meet the threshold.
- Give each piece of state one owner.
- Separate decisions from effects.
- Make interchangeable behavior explicit.
- Prefer types that make invalid states unrepresentable.

## Reliability

- Treat external input as untrusted.
- Bound resource consumption and define behavior at capacity.
- Make ownership, failure and recovery explicit.
- Keep correctness checks enabled in release builds.

## Performance

- Never block, allocate heap memory or copy buffers on hot paths.
- Avoid unnecessary work and idle wakeups.
- Justify optimizations with measurements.

## Verification

- Test observable behavior.
- Prove that state machines satisfy their safety and liveness requirements.
- Verify that tests detect the failures they claim to prevent.
- Never weaken correctness guarantees to improve performance.
