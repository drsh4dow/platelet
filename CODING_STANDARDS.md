# Coding standards

## Where code goes

Take the first match.

1. A Wayland or X11 interface: `src/compositor/core/protocols/<name>/`.
2. A rule about windows, focus, layout or locking: `src/compositor/core/desk/`.
3. When a monitor draws, and how: `src/compositor/core/frame/`.
4. Something people see around their windows: `src/shell/widgets/features/<name>/`.
5. A call to the kernel, a driver or a daemon: the package that already owns that device.
6. A message format two programs share: `src/shared/wire/`.

Make a folder a package only when its permissions or outside dependencies differ.

Policy we expect to swap or extend goes in one of two places:

- If people can change it while Platelet runs, such as the tiling layout, make it data: an enum with one function per choice.
- If it is fixed at startup, put it behind a service with one layer per choice.

## Services and layers

- Add a service only to reach outside the program or to swap policy at startup. Otherwise, write a plain function.
- Declare a service where it is used, in that package's own terms. No Vulkan, DRM or logind types in its operations.
- Ask for the narrowest `needs`. A function that only sends keys needs `Clients`, not all four services.
- Call `provide` only in `main`, in the first function of another thread, and in tests. Everything else declares `needs`.
- Name layers for what sets them apart: `Live` for the real machine, `Sim*` for tests, and the choice itself for policy.
- Declare expected failures in `fails`, as cases the caller can act on. Translate system errors inside the layer.
- A layer that acquires a resource releases it, with `defer` or by ownership.
- Whatever can wake an event loop is a layer over `os.Sources`. Test that everything that waits in it is listed: a loop sleeps through what isn't.

## Release checks

- Use types to rule out mistakes. State what a function needs and promises with `requires` and `ensures`. Use `assert` for internal rules in between. Keep checks on in release.
- Refuse bad data from apps, people, files, the network or drivers with `fails` or a protocol error before it reaches a check. A missing reply proves nothing about who still uses a buffer.
- Check important rules independently at both ends, before an effect can escape and again when it finishes. Plant real mistakes in disposable release builds. Measure CPU time, wakes, allocations and copies with checks on.
- Name the limit and the action at it for each loop, queue, table and wait. Say what wakes a wait and who cleans up. Bound recovery separately. Never recurse over app input.
- Let the caller decide. Keep calculations pure and functions within 70 lines. Name units (`size_bytes`, `delay_ns`). Check ranges before arithmetic and narrowing. Avoid blanket `@overflow(wrap)`.
- Before merging, `blood run purity.main` checks function length in production, arithmetic mode and both zero budgets. Run the fixed simulations, proofs and failure controls too.

## Pure Blood

- The only C we use is libc and the GPU vendors' Vulkan drivers. `src/helpers/` may also use libpam and libpipewire until Blood versions prove worth it. `tools/purity/libraries.blood` lists what each program may be linked with and which functions may open a library, and `blood run purity.main` checks every finished program against it. Ask the maintainer before adding to it.
- `core`, `events`, `widgets`, `wire` and `settings` reach the machine only through services. `src/shared/events/lent.blood` may carry descriptors, guard access to their numbers and simulate ownership with invalid descriptors. Only the inert declarations in `tools/purity/scan.blood` may use `std.os` there. Layers perform system calls, including descriptor duplication. `blood run purity.main` checks these boundaries.

## Hot path

Input, frames and client messages are the hot path.

- Reserve memory at startup or when the app or monitor arrives. Reuse buffers and prove it with `@budget(max_heap_allocs: 0, max_buffer_copies: 0)` in a test.
- Never wait for an app, the shell, a GPU or the disk.
- Try direct display before building any drawing work.
- Bound everything an app can grow, and decide what happens at the limit.
- Wake only for an event or a deadline. Never poll.

## State machines

Code whose next step depends on what happened before, such as locking, pausing or one monitor's frames, is a state machine.

- Prove it with `pkg/verify`: write a small model, explore every state, and check the rules that must always hold. Use `liveness` for what must happen in the end, such as a frame after a resume.
- Tie the model to the real code with `refine`, or `conform` if the code can't be restored to an earlier state. A proof about the model alone says nothing about Platelet.
- Accept only `.Proved`. `.Bounded` and `.Sampled` are not proofs. If a counter or queue has no limit, shrink it in the model and say why that loses nothing.
- Plant a bug for each rule and show with `verify.breaks` that the proof catches it.
- Keep decisions in functions that need no services, so they can be proved. The layer around them stays thin.
- Make impossible states impossible to write, with enums and `linear` types, before proving that they never happen.
- `requires` and `ensures` are checked while the program runs. They are not proofs.
- `liveness` only sees runs that go on. Give the model a step in which nothing happens, or it can't find a missed wakeup.
- Then plant bugs in the real code too, by hand, and see that a proof or test fails. A bug planted in the model or the test doesn't show that they are tied to the code.
- What the kernel, a driver or logind does is an assumption in the model. Name it there, and test it against the real thing.

## Tests

- Test compositor behavior through `Core.turn` with the simulated layers in `core/sim/`.
- Say what a person or an app would notice, not how the code does it.

## Documents

The code explains the architecture. The only documents are `AGENTS.md`, `GLOSSARY.md` and this file. Specs and decisions live in GitHub issues. Don't add ADRs or design documents.
