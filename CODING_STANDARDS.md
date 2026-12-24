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

## Services

Design in terms of our own services. Name what the caller needs, then write the layer that does it.

- Add a service where code meets the outside world, or where we expect to swap a policy, such as the tiling layout. Everything else is plain functions and values.
- Name operations in our terms, not the kernel's or a library's: `Screens.commit`, not `atomic_ioctl`. No raw descriptors, C structs or error numbers from below in its types.
- The package that decides owns the service. The package that does the work exports the layer.
- Raw `extern service`s stay inside the adapter that owns them. Only its layers and `main` name them.
- Ask for the fewest services a function needs. Fail with our own error types.
- Add behavior such as counting, logging or limits with a wrapping layer, not inside a live one.
- Every service has a simulated layer, and tests go through it.
- Wire layers in one place, in the entry package.

## Pure Blood

- The only C we link is libc and the GPU vendors' Vulkan drivers. `src/helpers/` may also use libpam and libpipewire until Blood versions prove worth it. Ask the maintainer before adding any other C library.
- `core`, `widgets`, `wire` and `settings` never touch the machine. They reach it through a service, and `blood run purity.main` enforces that.

## Hot path

Input, frames and client messages are the hot path.

- Allocate nothing. Reuse buffers and prove it with `@budget(max_heap_allocs: 0, max_buffer_copies: 0)` in a test.
- Never wait for an app, the shell, a GPU or the disk.
- Try direct display before building any drawing work.
- Bound everything an app can grow, and decide what happens at the limit.
- Wake only for an event or a deadline. Never poll.

## Tests

- Test compositor behavior through `Core.turn` with the simulated services in `core/sim/`.
- Say what a person or an app would notice, not how the code does it.

## Documents

The code explains the architecture. The only documents are `AGENTS.md`, `GLOSSARY.md` and this file. Specs and decisions live in GitHub issues. Don't add ADRs or design documents.
