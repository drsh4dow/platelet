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
3. Pass the result through Ready. Only Transfer.write can publish it; the
   storage owner must resolve the destination and check access under the same
   exclusion as revocation. Stop closes access immediately, even before Core
   receives the notification. Never publish a private frame directly.
4. One accepted frame occupies the slot through Stop, close or loss. Report
   Retired with its original receipt after the last use. A duplicate, wrong
   receipt or timeout cannot release a different use.

## Evidence and limits

- [Core cases](../src/compositor/core/sim/captures_tests.blood) use simulated
  clients, indicator, texture contents and receiver. The monitor substitution
  case accepted a whole monitor before Core retained the window-only mask.
- [Painter case](../src/compositor/painter/window_pixels_tests.blood) uploads
  two numbered sheets from an isolated Linux shared-memory file. It checks
  channel bytes, row padding, dimensions, device identity and retirement.
- The shipping GPU service declines capture. The shell consent logic is a
  test fixture. No trusted picker transport, continuous Stop visibility
  signal or PipeWire publisher connects these components in a desktop session.
  The portal rehearsal supplies synthetic authority. These checks cannot
  qualify a real call or physical display.
