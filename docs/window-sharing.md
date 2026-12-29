# Window sharing (#235)

Core carries the source mask from the private portal request to the picker.
Both Core and the portal check the choice against that mask. The question
identifies the request and stream. The selected window also binds the client,
window, picture lifetime, root surface lifetime and extent. Moving a window or
changing focus grants no new access.

## Software capture contract

Pair [WindowPixels](../src/compositor/core/services/window_pixels.blood)
with [UploadedWindows](../src/compositor/painter/window_pixels.blood) and
Drafting on the **same** serialized software painter. Keep the painter and
Core at the same revision throughout the copy. Run it outside the compositor
turn. Use increasing storage IDs and the session monotonic clock.

1. Pass the original portal mask to Ask. Wait for a trusted Chosen after
   consent and indicator presentation. Refuse a missing or mismatched indicator.
2. Call Core.window_frame for a private copy of a whole shared-memory root.
   Unsupported trees, transforms, crops, imports and incomplete uploads yield
   no frame. No monitor pixels or extra display reads are involved.
3. Pass the result through Ready. For this worker route, Transfer.write publishes it; the
   storage owner must resolve the destination and check access under the same
   exclusion as revocation. Stop closes access immediately, even before Core
   receives the notification. Never publish a private frame directly.
4. One accepted frame occupies the slot through Stop, close or loss. Report
   Retired with its original receipt after the last use. A duplicate, wrong
   receipt or timeout cannot release a different use.

## Private software preview

Use a fresh virtual session with two isolated shared-memory windows and
`platelet --preview SCRIPT --shell PATH --share-window SERIAL`. The host
supplies the connected Wayland socket on fd 3 and two fresh, nonblocking
Unix sequenced-packet pairs on fds 4 (control) and 5 (images). The decimal
serial must be nonzero and canonical. These descriptors are exclusive to
this invocation. The host controls the virtual seat and can already see the
whole preview. Never give these descriptors to an ordinary app.

- On fd 4 send [Ask](../src/shared/wire/cast.blood) for sources 2 and stream
  (helper 1, app 1, session SERIAL, stream 1) after the windows and shell
  are ready. Asked names a pending question. The host cannot send consent
  on either channel. The initial choice is the focused eligible window.
- The private shell displays the window number and title. Next window
  cycles eligible windows. Cancel is the default. Share replaces the picker
  with a top overlay. Only after the configured Stop panel is drawn and its
  frame callback arrives does the shell confirm the exact candidate.
  Core also checks the panel lifetime, geometry and scene order.
- Read a [WindowImage](../src/shared/wire/window_image.blood) and exactly
  one sealed file on fd 5. Check stream, request, increasing storage,
  dimensions, file size and seals. Pixels are tightly packed little-endian
  ARGB, one whole uploaded root, with no cursor. Close the copy and send
  ReadEnded on fd 4 with its request and storage to allow another revision.
  One copy may be outstanding. The sender retires the original immediately
  after the send attempt; the receiver owns only an independent copy.
- Stop sharing or Escape in the panel revokes the request. Cancel on fd 4,
  loss of the shell, covering the Stop panel, lock or target loss also ends
  delivery. Treat Stop, malformed packets and disconnect as terminal. Discard
  queued images and close both channels. An already handed-off copy cannot
  be recalled. Recovery requires a fresh session and consent.

[Core scenarios](../src/compositor/core/sim/captures_tests.blood),
[shell input](../src/shell/shell/share_panel_tests.blood) and the
[Linux receiver](../src/compositor/platelet/window_link_tests.blood)
exercise separate parts of this contract.

## Evidence and limits

- [Core cases](../src/compositor/core/sim/captures_tests.blood) use simulated
  clients, indicator, texture contents and receiver. The monitor substitution
  case accepted a whole monitor before Core retained the window-only mask.
- [Painter case](../src/compositor/painter/window_pixels_tests.blood) uploads
  two numbered sheets from an isolated Linux shared-memory file. It checks
  channel bytes, row padding, dimensions, device identity and retirement.
- The preview copies synchronously between turns. A busy software painter
  can delay input. It cannot prove physical presentation, uninterrupted
  hardware visibility or the ordering of concurrent events at a remote
  receiver. A callback alone does not establish visibility.
- Desktop GPU fences still decline capture. Desktop use needs asynchronous
  GPU readback with retirement, a trusted portal session binding and a
  PipeWire publisher. The portal executable currently accepts only its
  rehearsal mode. No desktop or hardware qualification follows from these
  preview and component checks.
