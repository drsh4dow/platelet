# Clipboard: ordinary Wayland clients

[Core](../src/compositor/core/protocols/data_device/selection.blood) publishes
the owner's formats to the focused client. The receiving client requests one
advertised MIME type and supplies a write descriptor. Core checks focus,
selection, object lifetime and format before the
[handoff](../src/compositor/clients/connections.blood). Only the applications
handle payload bytes. Core cannot recall an already delivered descriptor.

## Receiving a selection

Use one [events.clipboard.Receiver](../src/shared/events/clipboard.blood)
per connection. Provide [os.Clipboard](../src/shared/os/clipboard.blood)
for the Channel service. See the
[executable examples](../src/shared/os/clipboard_tests.blood).

1. Choose an advertised Format by exact MIME name. Call begin with the
   nonblocking read end of a fresh stream, a monotonic deadline in nanoseconds
   and the client's byte budget. A busy receiver closes the new read end
   and refuses the request. Only on acceptance send the write end with
   wl_data_offer.receive. Release the local write end on either outcome.
2. Associate the returned request number with this connection's offer,
   readiness and callback. Cancel on send failure, changed or cleared selection,
   loss of focus or authority, or user cancellation. Close on teardown.
   Dispatch selection events before acting on stream readiness.
3. Call advance on readiness or deadline. More needs another turn. For Waiting,
   poll watch(id) until the same deadline. For Sync, stop polling the stream
   and request wl_display.sync. Call confirm from its matching callback after
   processing preceding changes. Keep the deadline active through the callback.
4. Consume only Done. Stale leaves newer work alone. Failed discards the
   partial selection. Treat the payload as untrusted. Validate file URIs,
   order and copy/cut intent before initiating file operations. A selection
   grants no authority to delete files.

A round trip orders changes the compositor has processed. Wayland supplies
no payload length or owner completion receipt. A source that truncates its
own stream without losing ownership can still send a valid-looking prefix.
Applications needing stronger guarantees must validate their own format.

## Evidence for #211

- Run `blood test src/shared/os/clipboard_tests.blood` for the same contract
  against simulated reads and nonblocking Linux socket pairs. These cases
  supply the selection changes and callbacks explicitly.
- Run `tools/clipboard "$out/platelet"` with a short private TMPDIR. This
  optional check uses system Python with GTK4/PyGObject, cmp, coreutils and
  unprivileged user namespaces. It runs ordinary GTK processes against a
  private headless display. They use their own toolkit clipboard code.
- The rehearsal compared MIME and bytes for UTF-8 with CRLF, ordered
  percent-escaped file URIs and a cut selection. After three bytes of a
  3 MB transfer, the source exited. The receiver closed its pending stream,
  observed an empty selection and copied to a third client. Changing the
  expected %FF to %FE failed at byte 26 with status 1.
  Removing the receiver's changed handler also failed with status 1 at the
  empty-selection check because the pending stream survived.
- No physical display, installed file manager or filesystem move was tested.
  There is no clipboard history.
