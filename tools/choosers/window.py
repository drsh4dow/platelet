"""One GTK window that exports itself twice before it is drawn, and goes once FOLDER/NAME.close exists: window.py NAME FOLDER."""
import os, sys
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("GdkWayland", "4.0")
from gi.repository import GLib, GdkWayland, Gtk

name, folder = sys.argv[1:]
handles = []
Gtk.init()
window = Gtk.Window(title=name, default_width=300, default_height=200)


def exported(_toplevel, handle, *_):
    assert handle, "the compositor exports no windows"
    handles.append(handle)
    if len(handles) == 2:
        with open(f"{folder}/{name}.new", "w") as out:
            out.write("\n".join(handles))
        os.rename(f"{folder}/{name}.new", f"{folder}/{name}.window")


def mapped(_):
    for _ in range(2):
        assert window.get_surface().export_handle(exported)


def closes():
    if os.path.exists(f"{folder}/{name}.close"):
        window.destroy()
        return False
    return True


GLib.timeout_add(20, closes)
window.connect("map", mapped)
window.present()
GLib.MainLoop().run()
