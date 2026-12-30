"""The control: a file chooser backend that does as the title says, like `choosers`, but has no lines."""
import sys
from gi.repository import Gio, GLib

NODE = Gio.DBusNodeInfo.new_for_xml("""<node><interface name="org.freedesktop.impl.portal.FileChooser">
<method name="OpenFile"><arg type="o" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="in"/>
<arg type="s" direction="in"/><arg type="a{sv}" direction="in"/><arg type="u" direction="out"/>
<arg type="a{sv}" direction="out"/></method></interface></node>""")
bus = Gio.DBusConnection.new_for_address_sync(
    sys.argv[1], Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION)


def call(_bus, _sender, _path, _interface, _method, args, invocation):
    calls.append(invocation)
    title = args.unpack()[3]
    with open(sys.argv[3], "a") as log:
        log.write(f"host: show 1.{len(calls)} Open window=known title={title}\n")
    if title.startswith("confirm "):
        invocation.return_value(GLib.Variant("(ua{sv})", (0, {"uris": GLib.Variant("as", [sys.argv[2]])})))


calls = []
bus.register_object("/org/freedesktop/portal/desktop", NODE.interfaces[0], call, None, None)
Gio.bus_own_name_on_connection(bus, "org.freedesktop.impl.portal.desktop.platelet", 0, None, None)
GLib.MainLoop().run()
