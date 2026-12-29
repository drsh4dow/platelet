# Chooser parents

[Decision B4](https://github.com/drsh4dow/platelet/issues/166#issuecomment-8168698031) · [#227](https://github.com/drsh4dow/platelet/issues/227)

Core handles attachment over the [Clients service](../src/compositor/core/services/clients.blood).
The [protocol](../tools/protogen/xml/platelet/platelet-portal-v1.xml) generates
[shared request and event types](../src/shared/wire/wayland/platelet_portal_v1.blood).
Only the inherited shell connection may host a test chooser. Ordinary apps
can export their mapped toplevel using zxdg_exporter_v2. Handle generation
requires fresh session entropy. Keep the GTK route during qualification.

1. On the host connection, create a fresh xdg_toplevel and send Attach before
   mapping it. Use one attachment object per request, the original parent
   string and nonmodal = 0 unless the caller explicitly requested false for
   modal. A request token or app ID cannot select the parent.
2. Resolved carries a desktop window lifetime. Zero means the chooser is
   independent. A missing, malformed or expired name never binds later.
   Keep separate requests for all zero results. Serialize requests for
   each known parent before presenting them. A second concurrent attachment
   for a busy parent ends with code 2.
3. Core checks the relationship before every admission. Revocation, parent
   loss, loss of shell authority, lock and pause withdraw the chooser.
   Ended(2) terminates the request without a selection. Ignore events for
   retired requests. There is no timer while a person is choosing.
4. On cancellation or completion destroy the attachment before destroying
   the window. Destroy also releases an ended ticket. The connection owns
   all remaining objects and releases them on disconnect.

The compositor reserves 256 exports (eight per app) and 256 attachments,
following its activation request limits. Exhausting an object pool raises
a Wayland resource error. The backend must bound its own queue separately.
A raw XID only identifies the window currently mapped under that number.
After resolution the attachment follows the desktop window lifetime and
never looks up a reused XID.

[Client examples](../src/compositor/core/sim/chooser_tests.blood) cover
Wayland and X11, delivery of pointer and keyboard events, cancellation and
relationship loss. [Desktop examples](../src/compositor/core/desk/chooser_tests.blood)
cover workspace changes, stacking, focus and unplug.
