#!/usr/bin/python3 -I
"""A FileChooser backend without a window: answers every request at once with the addresses in the file ANSWER, a JSON object with
uris and, if the backend should say so, writable. For the cases that are about the portal alone.    backend.py ANSWER"""
import json, sys
from gi.repository import Gio, GLib

ARGUMENTS = '<arg type="o" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="in"/>' \
    '<arg type="a{sv}" direction="in"/><arg type="u" direction="out"/><arg type="a{sv}" direction="out"/>'
METHODS = ''.join(f'<method name="{m}">{ARGUMENTS}</method>' for m in ('OpenFile', 'SaveFile', 'SaveFiles'))
FACE = Gio.DBusNodeInfo.new_for_xml(f'<node><interface name="org.freedesktop.impl.portal.FileChooser">{METHODS}</interface></node>').interfaces[0]


def called(_bus, _sender, _path, _interface, _method, _args, invocation):
    with open(sys.argv[1]) as f:
        answer = json.load(f)
    results = {'uris': GLib.Variant('as', answer['uris'])}
    if 'writable' in answer:
        results['writable'] = GLib.Variant('b', answer['writable'])
    invocation.return_value(GLib.Variant('(ua{sv})', (0, results)))


Gio.bus_own_name(Gio.BusType.SESSION, 'org.freedesktop.impl.portal.desktop.trial', 0,
                 lambda bus, _: bus.register_object('/org/freedesktop/portal/desktop', FACE, called), None, lambda *_: sys.exit('no name'))
GLib.MainLoop().run()
