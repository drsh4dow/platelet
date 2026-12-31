#!/usr/bin/python3 -I
"""The app of the trial: asks the file portal, then tries what it can really do. The same file runs inside Flatpak and on the host.

    app.py ask OUT REQUEST     REQUEST is JSON: method, options for the portal, tries. Asks once, tries every address of the answer.
    app.py try OUT REQUEST     REQUEST is JSON: uris, tries, hold. Asks nothing. With hold it keeps every file open, writes OUT, waits for
                               OUT.go, and writes OUT.after with what the open files and the addresses still give.

It reports what it saw as JSON and judges nothing. OUT without a slash is a file in the app's own data folder."""
import errno, json, os, sys, time
from urllib.parse import unquote_to_bytes

PORTAL, OBJECT = 'org.freedesktop.portal.Desktop', '/org/freedesktop/portal/desktop'


def tried(action):
    try:
        got = action()
    except OSError as e:
        return errno.errorcode.get(e.errno, str(e.errno))
    return 'done' if got is None else got


def shown(data):
    return 'read ' + data.decode('utf-8', 'backslashreplace')


def read(path):
    with open(path, 'rb') as f:
        return shown(f.read(200))


def write_in_place(path, words):
    with open(path, 'r+b') as f:
        f.write(words)
        f.truncate()
        f.flush()
        os.fsync(f.fileno())


def create(path, words):
    with open(path, 'xb') as f:
        f.write(words)


def replace(path, words):
    beside = path + b'.new-by-app'
    create(beside, words)
    os.replace(beside, path)


def names(path):
    return sorted(os.fsdecode(n) for n in os.listdir(path))


def path_of(uri):
    return unquote_to_bytes(uri.removeprefix('file://'))


def address(uri, number, tries):
    """Everything this address allows. The words written tell on the disk which address was used."""
    path = path_of(uri)
    out = {'uri': uri, 'name': os.fsdecode(os.path.basename(path))}
    words = b'app %d' % number
    if os.path.isdir(path):
        out['names'] = tried(lambda: names(path))
        inside = {}
        for name in tries.get('inside', []):
            inside[name] = tried(lambda: read(os.path.join(path, os.fsencode(name))))
        out['inside'] = inside
        out['write inside'] = {n: tried(lambda: write_in_place(os.path.join(path, os.fsencode(n)), words)) for n in tries.get('write', [])}
        out['create inside'] = {n: tried(lambda: create(os.path.join(path, os.fsencode(n)), words)) for n in tries.get('create', [])}
        out['make folder'] = {n: tried(lambda: os.mkdir(os.path.join(path, os.fsencode(n)))) for n in tries.get('mkdir', [])}
        out['remove inside'] = {n: tried(lambda: os.unlink(os.path.join(path, os.fsencode(n)))) for n in tries.get('remove', [])}
    else:
        out['read'] = tried(lambda: read(path))
        if tries.get('save'):
            out['save'] = tried(lambda: open(path, 'wb').write(words) and None)
            out['read back'] = tried(lambda: read(path))
        if tries.get('in place'):
            out['in place'] = tried(lambda: write_in_place(path, words))
        if tries.get('replace'):
            out['replace'] = tried(lambda: replace(path, b'new ' + words))
    parent = os.path.dirname(path)
    out['beside'] = tried(lambda: names(parent))
    out['neighbours'] = {n: tried(lambda: read(os.path.join(parent, os.fsencode(n)))) for n in tries.get('neighbours', [])}
    out['create beside'] = {n: tried(lambda: create(os.path.join(parent, os.fsencode(n)), words)) for n in tries.get('create beside', [])}
    out['move beside'] = {n: tried(lambda: os.rename(path, os.path.join(parent, os.fsencode(n)))) for n in tries.get('move beside', [])}
    return out


def attempts(uris, tries):
    direct = {p: tried(lambda: names(os.fsencode(p)) if os.path.isdir(p) else read(os.fsencode(p))) for p in tries.get('direct', [])}
    return {'direct': direct, 'answers': [address(u, k, tries) for k, u in enumerate(uris)]}


def finish(out, result):
    with open(out + '.part', 'w') as f:
        json.dump(result, f)
    os.rename(out + '.part', out)


def ask(out, request):
    import gi
    from gi.repository import Gio, GLib
    variant = GLib.Variant
    bus, loop = Gio.bus_get_sync(Gio.BusType.SESSION), GLib.MainLoop()
    result = {'sandboxed': os.path.exists('/.flatpak-info'), 'before': attempts([], request['tries'])['direct']}
    bytes_of = lambda s: os.fsencode(s) + b'\0'
    kinds = {'multiple': lambda v: variant('b', v), 'directory': lambda v: variant('b', v), 'current_name': lambda v: variant('s', v),
             'current_folder': lambda v: variant('ay', bytes_of(v)), 'files': lambda v: variant('aay', [bytes_of(n) for n in v])}
    options = {k: kinds[k](v) for k, v in request['options'].items()} | {'handle_token': variant('s', 'trial')}

    def end(**more):
        result.update(more)
        result.update(attempts(result.get('uris', []), request['tries']))
        finish(out, result)
        loop.quit()

    def call(parent):
        sender = bus.get_unique_name()[1:].replace('.', '_')

        def answered(_bus, _sender, _path, _interface, _name, args):
            code, got = args.unpack()
            end(code=code, uris=got.get('uris', []), keys=sorted(got))
        bus.signal_subscribe(PORTAL, 'org.freedesktop.portal.Request', 'Response', f'{OBJECT}/request/{sender}/trial', None, 0, answered)

        def called(b, r):
            try:
                b.call_finish(r)
            except GLib.Error as e:
                end(code=None, ended=e.message)
        bus.call(PORTAL, OBJECT, 'org.freedesktop.portal.FileChooser', request['method'], variant('(ssa{sv})', (parent, 'Trial', options)),
                 None, 0, 60000, None, called)
        # Without this an app waits forever when the portal dies.
        Gio.bus_watch_name_on_connection(bus, PORTAL, 0, None, lambda *_: end(code=None, ended='the portal went away'))

    if os.environ.get('WAYLAND_DISPLAY'):
        gi.require_version('Gtk', '4.0')
        gi.require_version('GdkWayland', '4.0')
        from gi.repository import GdkWayland, Gtk  # noqa: F401
        Gtk.init()
        window = Gtk.Window(title='trial app', default_width=900, default_height=640)
        shown_at_last = lambda: window.get_surface().export_handle(lambda _t, handle, *_: call('wayland:' + handle)) and False
        window.connect('map', lambda _: GLib.timeout_add(2500, shown_at_last))
        window.present()
    else:
        call('')
    loop.run()


def hold(out, request):
    """What a running app keeps when its access is taken away."""
    files = [os.open(path_of(u), os.O_RDWR) for u in request['uris']]
    finish(out, attempts(request['uris'], request['tries']))
    while not os.path.exists(out + '.go'):
        time.sleep(.05)
    after = attempts(request['uris'], request['tries'])
    after['open files'] = [{'read': tried(lambda: shown(os.pread(f, 200, 0))), 'write': tried(lambda: os.pwrite(f, b'late', 0) and None)} for f in files]
    finish(out + '.after', after)


verb, place, wanted = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
if '/' not in place:
    place = os.path.join(os.environ['XDG_DATA_HOME'], place)
if verb == 'ask':
    ask(place, wanted)
elif wanted.get('hold'):
    hold(place, wanted)
else:
    finish(place, attempts(wanted['uris'], wanted['tries']))
