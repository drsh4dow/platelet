# Screenshot delivery (#234)

The trusted picker binds a single destination before sampling. File and
clipboard IDs belong to the current owner and connection; do not accept
application-supplied IDs, paths or pixels as authority.

## Choosing pixels

- Pass the physical press and release through
  [Core](../src/compositor/core/captures/selection.blood). Use the same
  press for the whole gesture. Discard it on cancellation, seat loss or
  shell replacement. A window press identifies the picture and root under
  the pointer. A different window under the release cannot take its place.
- A drag includes the logical cells under both endpoints. Project the
  resulting half-open rectangle once using the selected monitor's actual
  scale and upright mode. Crossing a monitor boundary refuses the request.
  Whole-screen capture uses the upright mode, including its rounded edge.
- The producer must supply the matching complete composition with the picker
  and cursor absent. A window requires its own isolated private copy. The
  output crop routine refuses window sources. Never substitute a rectangle
  from a monitor for a window. Retire any display storage independently
  before passing the completed private copy to the PNG worker.

## Publishing

Provide [PngWorker](../src/compositor/platelet/screenshots.blood) for the
[shared service](../src/shared/wire/screenshots.blood). Calls are serialized
outside Core's turn. One slot holds a private frame and its encoded PNG.
Use increasing request numbers. Begin binds one target. Prepare checks
the sample against the original grant and reserves the slot. Reject a busy
slot and stale completions. On deadline, loss or cancellation call cancel
with the original number. Drop failed work; never retry automatically.

For files, stage in the owner's private directory. Save consumes the staged
file. Cancel and worker teardown discard it. For the clipboard, clipboard_png
returns a single PNG for the source to offer as image/png. At either
handoff, resolve current authority and destination under the same exclusion
as revocation and keep that exclusion through publication. Use Closed on
any uncertainty. An already delivered selection cannot be recalled.

## Evidence boundaries

- [Core simulation](../src/compositor/core/sim/screenshots_tests.blood):
  a 125% monitor beside a 100% monitor, a forward drag using
  logical cells, and closing a selected window over another. Before fixing
  the source check, a 125% selection returned no source. At the bottom
  right, three by two logical cells cover four by two upright pixels.
- [Worker examples](../src/compositor/platelet/screenshots_tests.blood):
  numbered colours in a rotated monitor and an isolated window, decoded
  PNG channel bytes, stale and busy requests, revoked access and a
  pre-existing file. The same file contract runs on MemFs and a private
  Linux directory. The clipboard receiver uses an isolated socket pair.
- [GTK rehearsal](../tools/clipboard): two independent toolkit processes
  exchange a generated one-pixel PNG on a private Wayland display. This
  tests MIME routing separately from PNG production.

The desktop painter still declines capture. There is no trusted shell
picker connected to these gestures, desktop readback with retirement or
Wayland selection source connected to this worker. These checks cannot
qualify live screenshots, display read accounting on a GPU or hardware.
