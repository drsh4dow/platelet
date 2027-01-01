#!/usr/bin/python3 -B
"""What an app really gets from the file portal: a program of the computer and a Flatpak app that starts without any files, with the real
xdg-desktop-portal, the real document portal and, in the live groups, our own desktop, shell and file chooser.

It adds a user, installs Flatpak packages and kills services, so it runs only as root in a virtual machine made for it, which needs
Flatpak, xdg-desktop-portal, GTK 4, PyGObject, strace and the runtime of `make-apps.sh runtime`.

    touch /etc/platelet-sandbox-trial        in the virtual machine
    trial.py GROUP...                        next to app.py, backend.py, make-apps.sh and, for the live groups, the folder of PARTS

GROUPS   through our own chooser, with PARTS
         access       files and folders: what each address allows, what stays after a login, what a revocation takes
         saving       the same for one saved file and for several
         open, save   Documents or the portal dies at the first, the middle and the last address of a selection
         refusals     one file of the selection may only be read, or not even that
         without a window, with a backend that answers by itself
         access-alone, saving-alone    as above
         frontend     order, writable, and files that are gone or closed
         open-alone, save-alone, host-alone    the services die, as above
PARTS    diagnostics, shell, files, libwgpu_native.so, libvk_swiftshader.so, vk_swiftshader_icd.json and the shell's fonts, all in one folder

A line starts with `ok`, with `FAILED`, or with `LOST` where the answer said success but was shorter than the selection: that is the
frontend's defect, and the reason why GTK stays the default. LOST fails with --qualify, which a frontend has to pass before ours is chosen."""
import json, os, pwd, shutil, subprocess as sp, sys, time
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
APP, PERSON = 'org.example.Denied', 'sandbox-trial'
PLACES = ['the first', 'the middle one', 'the last']
NAMES = ['first.txt', 'odd \udcff%41.txt', 'third.txt']
qualify, faults, lost = '--qualify' in sys.argv, [], []


def fail(words):
    faults.append(words)
    print(f'FAILED {words}', flush=True)


def check(good, words, seen=''):
    if good:
        print(f'ok     {words}', flush=True)
    else:
        fail(f'{words}: {seen}')


def until(what, true, limit=20.0):
    end = time.monotonic() + limit
    while time.monotonic() < end:
        got = true()
        if got:
            return got
        time.sleep(.05)
    raise SystemExit(f'trial: never {what}')


# The person, their login and their programs

class Person:
    def __init__(self):
        sp.run(['useradd', '--create-home', PERSON], check=True)
        entry = pwd.getpwnam(PERSON)
        self.id, self.home = entry.pw_uid, Path(entry.pw_dir)
        # The desktop's trial program takes no bus below /run, so that it can never reach the one of a real session.
        extra = Path('/etc/systemd/user/dbus.socket.d')
        extra.mkdir(parents=True)
        (extra / 'trial.conf').write_text('[Socket]\nListenStream=\nListenStream=%h/trial-bus\nSymlinks=%t/bus\n')
        self.bus = self.home / 'trial-bus'
        self.run_dir = Path(f'/run/user/{self.id}')
        self.slice = Path(f'/sys/fs/cgroup/user.slice/user-{self.id}.slice')

    def login(self):
        sp.run(['systemd-run', '--quiet', '--collect', '--unit=sandbox-trial-login', f'--property=User={PERSON}', '--property=PAMName=login', '--property=TTYPath=/dev/tty1',
                '--property=StandardInput=tty-force', '--property=UtmpIdentifier=tty1', '--property=UtmpMode=user',
                '--property=Environment=XDG_SEAT=seat0 XDG_VTNR=1 XDG_SESSION_TYPE=tty XDG_SESSION_CLASS=user', 'sleep', 'infinity'], check=True)
        until('a login', lambda: (self.run_dir / 'bus').exists())
        self.group = self.slice / f'user@{self.id}.service/app.slice/sandbox-trial.scope'
        self.group.mkdir(parents=True, exist_ok=True)

    def logout(self):
        sp.run(['loginctl', 'terminate-user', PERSON], check=True)
        until('logged out', lambda: not self.run_dir.exists() and not self.slice.exists(), 40)

    def begin(self, *command, env={}, **how):
        """Starts a program of the person, below their service manager as every app is."""
        base = {'PATH': '/usr/bin', 'HOME': str(self.home), 'LANG': 'C.UTF-8', 'XDG_RUNTIME_DIR': str(self.run_dir), 'DBUS_SESSION_BUS_ADDRESS': f'unix:path={self.run_dir}/bus'}
        inside = ['sh', '-c', 'echo $$ >"$0/cgroup.procs" && exec "$@"', str(self.group), 'setpriv', f'--reuid={self.id}', f'--regid={self.id}', '--init-groups', *map(str, command)]
        return sp.Popen(inside, env=base | env, cwd='/', stdin=sp.DEVNULL, **how)

    def does(self, *command, limit=60, **how):
        started = self.begin(*command, stdout=sp.PIPE, stderr=sp.STDOUT, text=True, **how)
        try:
            words, _ = started.communicate(timeout=limit)
        except sp.TimeoutExpired:
            started.kill()
            raise SystemExit(f'trial: {command[:3]} did not end')
        if started.returncode:
            raise SystemExit(f'trial: {command[:4]} ended with {started.returncode}: {words[-1500:]}')
        return words


def call(method, signature='', *args, service='org.freedesktop.portal.Documents', path='/org/freedesktop/portal/documents', face=None):
    said = person.does('busctl', '--user', '--json=short', 'call', service, path, face or service, method, *([signature] if signature else []), *args)
    return json.loads(said)['data'] if said.strip() else []


def wake():
    """Starts Documents if it is gone. Right after its end the bus can still hand out the old one."""
    ping = ['busctl', '--user', 'call', 'org.freedesktop.portal.Documents', '/org/freedesktop/portal/documents', 'org.freedesktop.portal.Documents', 'GetMountPoint']
    until('Documents', lambda: person.begin(*ping, stdout=sp.DEVNULL, stderr=sp.DEVNULL).wait(30) == 0)


def records(app=APP):
    """The document records of the app: address on the disk by number, asked of the document portal itself."""
    numbers = call('List', 's', app)[0]
    out = {}
    for number in numbers:
        path, rights = call('Info', 's', number)
        out[number] = (bytes(path).rstrip(b'\0'), sorted(rights.get(app, [])))
    return out


def on_disk():
    """What is really saved. Documents answers before that, and a second service writes it down a little later."""
    return (person.home / '.local/share/flatpak/db/documents').read_bytes()


def next_login(there, gone=()):
    until('saved', lambda: all(n.encode() in on_disk() for n in there) and not any(n.encode() in on_disk() for n in gone))
    person.logout()
    person.login()
    wake()


def main_pid(unit):
    pid = person.does('systemctl', '--user', 'show', '--property=MainPID', '--value', unit).strip()
    return int(pid)


def journal(unit, since):
    return sp.run(['journalctl', '--no-pager', '-o', 'cat', f'--since=@{since:.3f}', f'_SYSTEMD_USER_UNIT={unit}'], stdout=sp.PIPE, text=True).stdout


def use(backend):
    """The person's own choice of a chooser, as portals.conf(5) describes it."""
    folder = person.home / '.config/xdg-desktop-portal'
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'portals.conf').write_text(f'[preferred]\ndefault=none\norg.freedesktop.impl.portal.FileChooser={backend}\n')
    sp.run(['chown', '-R', PERSON, person.home / '.config'], check=True)
    person.does('systemctl', '--user', 'restart', 'xdg-desktop-portal.service')
    until('a portal', lambda: main_pid('xdg-desktop-portal.service'))
    wake()


# Files, requests and what came of them

count = 0


def folder_of_files(names=NAMES, extra=()):
    """A folder of its own for each case, so that no record of an earlier one is used again."""
    global count
    count += 1
    place = person.home / f'Case {count}'
    place.mkdir()
    for n in [*names, *extra]:
        (place / n).write_text(f'person {os.fsencode(n).decode("utf-8", "backslashreplace")}')
    sp.run(['chown', '-R', f'{PERSON}:', place], check=True)
    return place


def uri(path):
    return 'file://' + quote(os.fsencode(path))


def told(path):
    return path.read_bytes().decode('utf-8', 'backslashreplace') if path.is_file() else None


def command(sandboxed, verb, out, request):
    if sandboxed:
        return ['flatpak', 'run', APP, verb, out, json.dumps(request)], person.home / f'.var/app/{APP}/data/{out}'
    place = person.home / out
    return [HERE / 'app.py', verb, place, json.dumps(request)], place


def tell(sandboxed, uris, tries):
    """A fresh start of the app that asks for nothing and only tries addresses it had before."""
    line, place = command(sandboxed, 'try', 'again', {'uris': uris, 'tries': tries})
    place.unlink(missing_ok=True)
    person.does(*line)
    return json.loads(place.read_text())


KEYS = {'open': ['key Ctrl+A', 'wait 300ms', 'key Return'], 'first': ['key Return'], 'folder': ['key Tab', 'key Tab', 'wait 300ms', 'key Return']}


def ask(sandboxed, method, options, tries, keys=None):
    """One request. With keys a person answers it in our chooser; without, backend.py has its answer already."""
    out = f'answer-{count}'
    line, place = command(sandboxed, 'ask', out, {'method': method, 'options': options, 'tries': tries})
    place.unlink(missing_ok=True)
    if keys is None:
        person.does(*line, limit=60)
    else:
        desktop(line, place, keys)
    return {'uris': []} | json.loads(place.read_text())


def desktop(line, place, keys):
    room = person.home / 'desktop'
    room.mkdir(exist_ok=True)
    (room / 'client').write_text('#!/bin/sh\ncase $WAYLAND_DISPLAY in /*) ;; *) WAYLAND_DISPLAY=$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY ;; esac\nexport WAYLAND_DISPLAY '
                                 f'XDG_RUNTIME_DIR={person.run_dir} DBUS_SESSION_BUS_ADDRESS=unix:path={person.run_dir}/bus HOME={person.home} GSK_RENDERER=cairo GTK_A11Y=none GSETTINGS_BACKEND=memory GIO_USE_VFS=local\nexec "$@"\n')
    (room / 'request').write_text('#!/bin/sh\nexec ' + ' '.join("'" + str(p).replace("'", "'\\''") + "'" for p in [room / 'client', *line]) + f' >{room}/client.log 2>&1\n')
    (room / 'answered').write_text(f'#!/bin/sh\nfor _ in $(seq 400); do [ ! -e "{place}" ] || exit 0; sleep .05; done; exit 1\n')
    (room / 'shell').write_text(f'#!/bin/sh\nexport HOME={person.home} LD_LIBRARY_PATH=/opt/parts VK_DRIVER_FILES=/opt/parts/vk_swiftshader_icd.json PLATELET_FONTS=/opt/parts/fonts XDG_DATA_DIRS=/usr/share TZ=UTC\n'
                               f'exec /opt/parts/shell "$@" 2>>{room}/shell.log\n')
    script = ['monitor DP-1 1280x900@60', 'limit 60s', 'wait 1500ms', f'start {room}/request', 'until DP-1.windows = 4', 'wait 6s', *keys, f'run {room}/answered', 'until DP-1.windows <= 3']
    (room / 'script').write_text('\n'.join(script) + '\n')
    sp.run(['chown', '-R', PERSON, room], check=True)
    for n in ('client', 'request', 'answered', 'shell'):
        (room / n).chmod(0o755)
    env = {'LD_LIBRARY_PATH': '/opt/parts', 'VK_DRIVER_FILES': '/opt/parts/vk_swiftshader_icd.json', 'PLATELET_FONTS': '/opt/parts/fonts', 'XDG_DATA_DIRS': '/usr/share'}
    started = person.begin('/opt/parts/diagnostics', '--headless', room / 'script', '--gpu', 'none', '--pixels', '--shell', room / 'shell', '--session-bus', person.bus,
                           env=env, stdout=open(room / 'desktop.json', 'w'), stderr=open(room / 'desktop.log', 'w'))
    try:
        code = started.wait(120)
    except sp.TimeoutExpired:
        started.kill()
        code = 'too long'
    if code or not place.exists():
        tails = {n: (room / n).read_text(errors='replace')[-700:] for n in ('desktop.log', 'shell.log', 'client.log') if (room / n).exists()}
        raise SystemExit(f'trial: the desktop ended with {code}, answer {place.exists()}: {tails}')


# Accidents at an exact moment, with strace as the hand that stops a service

DOCUMENTS, FRONTEND, STORE = 'xdg-document-portal.service', 'xdg-desktop-portal.service', 'xdg-permission-store.service'


class Accident:
    """Kills the service, or lets one call of the kernel fail, when it touches PATH for the TIMES-th time."""
    def __init__(self, unit, call, path, times=1, what='signal=KILL', whole=False):
        self.log = Path(f'/run/sandbox-trial-{count}.strace')
        call_name = call.split(',')[0]
        self.unit, self.pid = unit, main_pid(unit)
        self.tracer = sp.Popen(['strace', '-f', '-p', str(self.pid), *([] if whole else ['-P', os.fsencode(path)]), '-e', f'trace={call}', '-e', f'inject={call_name}:{what}:when={times}{"+" if whole else ""}', '-o', self.log],
                               stdin=sp.DEVNULL, stdout=sp.DEVNULL, stderr=sp.PIPE)
        until('traced', lambda: all('TracerPid:\t0' not in (t / 'status').read_text() for t in Path(f'/proc/{self.pid}/task').iterdir()))

    def end(self):
        """Whether the service that was there is gone. A new one may have started already."""
        gone = not Path(f'/proc/{self.pid}').exists()
        self.tracer.terminate()
        self.tracer.wait()
        return gone


# What an answer is worth

def number_of(address_of_app):
    _, inside, rest = address_of_app.partition(f'file://{person.run_dir}/doc/')
    return rest.split('/')[0] if inside else None


def useless(answer, k, name):
    """Why the k-th address is not worth the file NAME that it stands for: what the app itself got there, or nothing if all is well."""
    if os.fsencode(answer['name']) != os.fsencode(name):
        return f'an address of {show(answer["name"])} for {show(name)}'
    if 'names' in answer:
        return None if isinstance(answer['names'], list) else f'a folder that gives {answer["names"]}'
    if 'save' in answer:
        # It may be new or not, and then it has what the app wrote.
        return None if answer['save'] == 'done' and answer['read back'] == f'read app {k}' else f'{show(name)} can\'t be saved: {answer["save"]}, {answer["read back"]}'
    return None if answer['read'] == f'read person {show(name)}' else f'{show(name)} reads {answer["read"]}'


def judge(words, got, targets, sandboxed=True, spoiled=False):
    """Compares the answer with the selection, one by one, with the records, which are asked of Documents and not of the answer, and
    with what the app got at each address. Only a request that was SPOILED on purpose may end without files."""
    known = records()
    uris, code = got.get('uris', []), got['code']
    wanted = [os.fsencode(t) for t in targets]
    said = [os.path.basename(os.fsencode(uri_path(u))) for u in uris]
    recorded = [known.get(number_of(u), (None, []))[0] if sandboxed else os.fsencode(uri_path(u)) for u in uris]
    kept = [p for p, _ in known.values() if p in wanted]
    missing = [t for t in wanted if os.path.basename(t) not in said]
    in_order = said == [os.path.basename(t) for t in wanted if t not in missing] and all(p is None or p in wanted and os.path.basename(p) == n for p, n in zip(recorded, said))
    line = f'{words}: answer {code}, {len(uris)} of {len(targets)}, records for {len(kept)}'
    bad = [why for k, (a, t) in enumerate(zip(got.get('answers', []), wanted)) if (why := useless(a, k, os.path.basename(t)))]
    if code == 0 and recorded == wanted and (bad or len(got.get('answers', [])) != len(wanted)):
        fail(f'{line}, in order, and no use to the app: {bad}')
    elif code == 0 and recorded == wanted:
        print(f'ok     {line}, in order', flush=True)
    elif spoiled and code != 0 and not uris:
        print(f'ok     {line}: nothing given, and the app knows it ({got.get("ended", code)})', flush=True)
    elif code == 0 and in_order:
        lost.append(words)
        dead = [show(os.fsdecode(n)) for n, p in zip(said, recorded) if p is None]
        print(f'LOST   {line}: success without {", ".join(show(os.path.basename(os.fsdecode(t))) for t in missing)}{f", and with an address for {dead} that has no record" if dead else ""}', flush=True)
    else:
        fail(f'{line}: {"MIXED" if uris else "nothing given without a reason"}, {said}, {recorded}')
    return known


def uri_path(u):
    from urllib.parse import unquote_to_bytes
    return os.fsdecode(unquote_to_bytes(u.removeprefix('file://')))


def show(name):
    return os.fsencode(name).decode('utf-8', 'backslashreplace')


def pairs(names, folder):
    """What an app does that takes the k-th address for the k-th name it asked for: which name on the disk got which words."""
    return {show(n): told(folder / n) for n in names}


# The groups

SAVED = ['z.txt', 'odd \udcff%41.txt', 'a.txt']
OPEN = {'in place': True, 'neighbours': ['.neighbour.txt', *NAMES], 'create beside': ['made-by-app.txt']}
SAVE = {'save': True, 'neighbours': ['.neighbour.txt', *SAVED]}


def asking(window):
    """How requests are answered in a group: by a person in our chooser, or at once by backend.py with TARGETS."""
    backend = None if window else backend_alone()
    if window:
        use('platelet')

    def request(sandboxed, method, options, tries, keys, targets):
        if not window:
            answer(targets, writable=True)
        return ask(sandboxed, method, options, tries, KEYS[keys] if window else None)
    return backend, request


def access(window):
    """Files and folders that are opened, one request after the other, and everything that an app can do with the answers."""
    backend, request = asking(window)
    closed = [str(person.home / 'Case 2/first.txt'), str(person.home / '.config')]

    place = folder_of_files(extra=['.neighbour.txt'])
    got = request(False, 'OpenFile', {'multiple': True, 'current_folder': str(place)}, {'in place': True}, 'open', [place / n for n in NAMES])
    judge('host, three files', got, [place / n for n in NAMES], sandboxed=False)
    check(not got['sandboxed'] and not records(), 'host: the addresses are those of the disk, and there is no record', records())
    check(pairs(NAMES, place) == {show(n): f'app {k}' for k, n in enumerate(NAMES)}, 'host: each file got the words for its own address', pairs(NAMES, place))

    place = folder_of_files(extra=['.neighbour.txt'])
    ids = [(place / n).stat().st_ino for n in NAMES]
    got = request(True, 'OpenFile', {'multiple': True, 'current_folder': str(place)}, OPEN | {'direct': closed}, 'open', [place / n for n in NAMES])
    check(got['sandboxed'] and all(v == 'ENOENT' for v in got['before'].values()), 'Flatpak: the app starts without any of these files', got['before'])
    check(all(v == 'ENOENT' for v in got['direct'].values()), 'Flatpak: after the answer their own places are still closed', got['direct'])
    opened = place
    known = judge('Flatpak, three files', got, [place / n for n in NAMES])
    files = got['answers']
    check([a['read'] for a in files] == [f'read person {show(n)}' for n in NAMES], 'Flatpak: each address reads its own file', files)
    check(pairs(NAMES, place) == {show(n): f'app {k}' for k, n in enumerate(NAMES)} and ids == [(place / n).stat().st_ino for n in NAMES],
          'Flatpak: writing in place changes that very file on the disk', pairs(NAMES, place))
    check(all(a['beside'] == [n] for a, n in zip(files, NAMES)) and all(v == 'ENOENT' for a in files for n, v in a['neighbours'].items() if n != a['name']),
          'Flatpak: beside a chosen file nothing shows and nothing opens, chosen or not', [(a['beside'], a['neighbours']) for a in files])
    new = sorted(p.name for p in place.iterdir() if p.name not in [*NAMES, '.neighbour.txt'])
    check(told(place / '.neighbour.txt') == 'person .neighbour.txt' and all(n.startswith('.xdp-') for n in new), 'Flatpak: a file made beside a chosen one changes no neighbour and gets no name of its own on the disk', new)
    print(f'       made beside a chosen one: {[a["create beside"] for a in files]}')
    print(f'       what that leaves on the disk: {new}')
    print(f'       the home folder that the app sees: {tell(True, [], {"direct": [str(person.home)]})["direct"]}')
    print(f'       rights in the records: {sorted({tuple(r) for _, r in known.values()})}')

    around = folder_of_files(names=['outside.txt'])
    inside = around / 'chosen'
    (inside / 'deep/deeper').mkdir(parents=True)
    (around / 'other').mkdir()
    for p, w in {inside / 'top.txt': 'top', inside / 'deep/deeper/low.txt': 'low', inside / 'old.txt': 'old', inside / 'locked.txt': 'locked', around / 'other/secret.txt': 'secret'}.items():
        p.write_text(w)
    os.symlink('../outside.txt', inside / 'link out')
    os.symlink('top.txt', inside / 'link in')
    sp.run(['chown', '-hR', f'{PERSON}:', around], check=True)
    (inside / 'locked.txt').chmod(0o444)
    tries = {'inside': ['top.txt', 'deep/deeper/low.txt', 'link in', 'link out', '../other/secret.txt', '../outside.txt'], 'write': ['top.txt', 'deep/deeper/low.txt', 'locked.txt'],
             'create': ['deep/new.txt'], 'mkdir': ['made'], 'remove': ['old.txt'], 'neighbours': ['other/secret.txt', 'outside.txt']}
    got = request(True, 'OpenFile', {'directory': True, 'current_folder': str(inside)}, tries, 'folder', [inside])
    judge('Flatpak, a folder', got, [inside])
    a = got['answers'][0] if got['answers'] else {}
    seen = a.get('inside', {})
    check(seen.get('top.txt') == 'read top' and seen.get('deep/deeper/low.txt') == 'read low' and seen.get('link in') == 'read top', 'folder: everything below it can be read', seen)
    check(told(inside / 'top.txt') == 'app 0' and told(inside / 'deep/deeper/low.txt') == 'app 0' and told(inside / 'deep/new.txt') == 'app 0' and (inside / 'made').is_dir() and not (inside / 'old.txt').exists(),
          'folder: below it files can be written, made and removed, at every depth', a)
    check(a.get('write inside', {}).get('locked.txt') == 'EACCES' and told(inside / 'locked.txt') == 'locked', 'folder: a file that the person may not write stays closed', a)
    check(seen.get('link out') == 'ENOENT' and all(seen.get(n) == 'ENOENT' for n in ('../other/secret.txt', '../outside.txt')) and all(v == 'ENOENT' for v in a['neighbours'].values()) and a['beside'] == ['chosen'],
          'folder: a link out of it, the folder above and the one beside it lead nowhere', (seen, a))
    everything = [*(a['uri'] for a in files), *got['uris']]
    stays(everything, closed)
    taken(everything, closed)
    third = everything[2]
    done = tell(True, [third], {'replace': True})['answers'][0]['replace']
    check(done == 'done' and told(opened / NAMES[2]) == 'new app 0', 'saving as many apps do, with a new file that takes the place of the old one, arrives on the disk', (done, told(opened / NAMES[2])))
    done = tell(True, [third], {'create beside': ['.neighbour.txt'], 'move beside': ['.neighbour.txt']})['answers'][0]
    check(told(opened / '.neighbour.txt') == 'person .neighbour.txt', 'moving a chosen file over a neighbour leaves the neighbour as it was', done)
    print(f'       that move: {done["move beside"]}, and the chosen file under its own name now: {told(opened / NAMES[2])}')
    if backend:
        backend.kill()


def saving(window):
    """One and several files that are saved, and what stays of that."""
    backend, request = asking(window)
    place = folder_of_files(names=['.neighbour.txt'])
    got = request(True, 'SaveFile', {'current_name': 'report.txt', 'current_folder': str(place)}, SAVE, 'first', [place / 'report.txt'])
    judge('Flatpak, saving one', got, [place / 'report.txt'])
    check(got['answers'][0]['read'] == 'ENOENT' and told(place / 'report.txt') == 'app 0', 'saving: the file is not there before, and the app makes it', got['answers'])
    saved = got['uris']

    place = folder_of_files(names=['.neighbour.txt', 'a.txt'])
    real = ['z.txt', SAVED[1], 'a (2).txt']
    got = request(True, 'SaveFiles', {'files': SAVED, 'current_folder': str(place)}, SAVE, 'first', [place / n for n in real])
    judge('Flatpak, saving three, one name taken', got, [place / n for n in real])
    check(pairs(real, place) == {show(n): f'app {k}' for k, n in enumerate(real)} and told(place / 'a.txt') == 'person a.txt', 'saving three: each name got its own words, and the taken one is unchanged', pairs(real, place))
    check(all(v == 'ENOENT' for x in got['answers'] for n, v in x['neighbours'].items() if n != x['name']), 'saving three: no address shows another', got['answers'])

    stays([*saved, *got['uris']], [str(place), str(person.home / '.config')])
    cut_short(saved[0])
    if backend:
        backend.kill()


def stays(everything, closed):
    before = records()
    tries = {'direct': closed, 'inside': ['top.txt'], 'neighbours': ['.neighbour.txt', 'outside.txt']}

    def opens(words):
        got = tell(True, everything, tries)
        good = [a.get('read', a.get('inside', {}).get('top.txt', '')).startswith('read ') for a in got['answers']]
        check(all(good) and all(v == 'ENOENT' for v in got['direct'].values()) and all(v == 'ENOENT' for a in got['answers'] for v in a['neighbours'].values()), words, got)

    opens(f'after the app ended: a new start of it opens all {len(everything)} addresses without asking, and nothing else')
    next_login(before)
    check(records() == before and len(before) == len(everything), 'after a new login: the records are the same, one for each address', (before, records()))
    opens(f'after a new login: the app still opens all {len(everything)} addresses, and nothing else')


def cut_short(address):
    """A record is deleted, and the computer stops before that is saved. This only reports: it is how the document portal works today."""
    number = number_of(address)
    slow = Accident(STORE, 'fsync', person.home, 1, 'delay_enter=20s', whole=True)
    call('Delete', 's', number)
    at_once = number not in records()
    ends = [main_pid(unit) for unit in (STORE, DOCUMENTS)]
    for unit in (STORE, DOCUMENTS):
        person.does('systemctl', '--user', 'kill', '--signal=KILL', unit)
    slow.end()
    until('both ended', lambda: not any(Path(f'/proc/{p}').exists() for p in ends))
    wake()
    read = tell(True, [address], {})['answers'][0]['read']
    print(f'       deleted, gone from the records: {at_once}, stopped before it was saved, in the records again: {number in records()}, and the app gets: {read}')


def taken(everything, closed):
    """Three files and a folder. A running app loses the right to write the first file and all rights to the second."""
    line, place = command(True, 'try', 'held', {'uris': everything[:2], 'tries': {'in place': True}, 'hold': True})
    for end in ('', '.go', '.after'):
        Path(f'{place}{end}').unlink(missing_ok=True)
    app = person.begin(*line)
    until('two open files', place.exists)
    call('RevokePermissions', 'ssas', number_of(everything[0]), APP, '1', 'write')
    call('RevokePermissions', 'ssas', number_of(everything[1]), APP, '4', 'read', 'write', 'grant-permissions', 'delete')
    Path(f'{place}.go').touch()
    app.wait(20)
    after = json.loads(Path(f'{place}.after').read_text())
    check(after['answers'][0]['read'] == 'read app 0' and after['answers'][0]['in place'] == 'EACCES', 'revoked writing: the running app still reads the file and cannot write it', after)
    check(after['answers'][1]['read'] in ('ENOENT', 'EACCES'), 'revoked everything: the running app cannot open the file again', after)
    # Neither Documents nor a desktop can close a file that is open already.
    check(after['open files'] == [{'read': 'read app 0', 'write': 'done'}, {'read': 'read app 1', 'write': 'done'}], 'what the running app had open before stays open to it, for writing too', after)
    now = records()
    check(now[number_of(everything[0])][1] == ['grant-permissions', 'read'] and number_of(everything[1]) not in now, 'the records say the same', now)
    call('Delete', 's', number_of(everything[3]))
    tries = {'direct': closed, 'inside': ['top.txt']}

    def left():
        return [a.get('read', a.get('inside')) for a in tell(True, everything, tries)['answers']]
    said = left()
    check(said[0].startswith('read ') and said[1] == said[3] == 'ENOENT' and said[2].startswith('read '), 'a new start: what was revoked is closed, a whole folder too, and the rest is open', said)
    next_login(now.keys() - {number_of(everything[3])}, [number_of(everything[3])])
    again = left()
    check(again == said, 'after another login: revoked is still revoked', again)


def interrupted(unit, k, method, sandboxed, keys, what='signal=KILL'):
    """One selection of three in which UNIT dies, or gets an error of the disk, while it works on the k-th."""
    dies = what == 'signal=KILL'
    saves = method == 'SaveFiles'
    names = SAVED if saves else NAMES
    place = folder_of_files(names=[] if saves else names)
    targets = [place / n for n in names]
    options = {'files': names, 'current_folder': str(place)} if saves else {'multiple': True, 'current_folder': str(place)}
    if keys is None:
        answer(targets)
    wake()
    # The frontend opens each file, or the folder once for each name. Documents asks twice for the flags of a folder that it was handed.
    times = 1 if not saves else k + 1 if unit == FRONTEND else 2 * k + 1
    began = time.time()
    accident = Accident(unit, 'openat' if unit == FRONTEND else 'fcntl', place if saves else targets[k], times, what)
    got = ask(sandboxed, method, options, {'save' if saves else 'in place': True}, keys)
    words = f'{"Flatpak" if sandboxed else "host"}, {method}, {"Documents" if unit == DOCUMENTS else "the portal"} {"dies" if dies else "gets an error of the disk"} at {PLACES[k]}'
    died = accident.end()
    if sandboxed:
        # strace marks a call that it spoiled, but not one at which it only killed the program.
        check(died == dies and (dies or 'INJECTED' in accident.log.read_text()), f'{words}: it really happened', accident.log.read_text()[-400:])
    wake()
    until('the portal back', lambda: person.does('busctl', '--user', 'call', 'org.freedesktop.portal.Desktop', '/org/freedesktop/portal/desktop', 'org.freedesktop.DBus.Peer', 'Ping') is not None)
    known = judge(words, got, targets, sandboxed, spoiled=sandboxed)
    if sandboxed:
        said = [os.path.basename(os.fsencode(uri_path(u))) for u in got['uris']]
        stored = [p for p, _ in known.values()]
        check(os.fsencode(names[k]) not in said and (got['code'] != 0 or said[:k] == [os.fsencode(n) for n in names[:k]]) and os.fsencode(targets[k]) not in stored, f'{words}: at that very address', (said, stored))
        for l in journal(FRONTEND, began).splitlines():
            if 'Failed to register' in l:
                print(f'       the portal: {l[-150:]}')
    print(f'       the app at each address: {[(show(a["name"]), a.get("save", a.get("in place"))) for a in got["answers"]]}')
    if saves and got['answers']:
        print(f'       an app that writes its k-th file to the k-th address leaves: {pairs(names, place)}')
    if got['uris']:
        later = tell(sandboxed, got['uris'], {})
        print(f'       after a new start of the app: {[(show(a["name"]), a["read"]) for a in later["answers"]]}')


def backend_alone():
    started = person.begin(HERE / 'backend.py', person.home / 'backend.json')
    until('a backend', lambda: 'org.freedesktop.impl.portal.desktop.trial ' in person.does('busctl', '--user', 'list'))
    use('trial')
    return started


def answer(paths, **more):
    (person.home / 'backend.json').write_text(json.dumps({'uris': [uri(p) for p in paths]} | more))


def may_only_be_read(keys):
    """Files that the person cannot write. Rights of the disk stay as they are, whatever a record says."""
    for k in range(3):
        place = folder_of_files()
        (place / NAMES[k]).chmod(0o444)
        if keys is None:
            answer([place / n for n in NAMES], writable=True)
        got = ask(True, 'OpenFile', {'multiple': True, 'current_folder': str(place)}, {'in place': True}, keys)
        words = f'Flatpak, three files, {PLACES[k]} may only be read'
        judge(words, got, [place / n for n in NAMES])
        said = [(a['read'][:5], a['in place']) for a in got['answers']]
        check(said == [('read ', 'EACCES' if i == k else 'done') for i in range(3)], f'{words}: it can be read, and only the others written', said)


def handed_over():
    """Files that the person cannot read, from a backend that doesn't look."""
    for names, k in ((NAMES, 0), (NAMES, 1), (NAMES, 2), (['only.txt'], 0)):
        place = folder_of_files(names=names)
        (place / names[k]).chmod(0)
        answer([place / n for n in names], writable=True)
        words = f'Flatpak, three files, {PLACES[k]} cannot be read' if len(names) > 1 else 'Flatpak, one file that cannot be read'
        judge(words, ask(True, 'OpenFile', {'multiple': True}, {}), [place / n for n in names], spoiled=True)


def held_back():
    """The same files in our chooser: it says which one, gives nothing, and keeps the choice for when the file opens."""
    room = person.home / 'desktop'
    room.mkdir(exist_ok=True)
    for k in range(3):
        place = folder_of_files()
        (place / NAMES[k]).chmod(0)
        _, out = command(True, 'ask', f'answer-{count}', {})
        steps = {'silent': f'export XDG_RUNTIME_DIR={person.run_dir} DBUS_SESSION_BUS_ADDRESS=unix:path={person.run_dir}/bus\n[ ! -e "{out}" ] && records=$(flatpak documents --columns=origin) || exit 1\n'
                           f'case $records in *"{place.name}/"*) exit 1 ;; esac\n', 'give': 'chmod 644 "$(cat "$0.path")"\n'}
        for name, lines in steps.items():
            (room / name).write_text('#!/bin/sh\n' + lines)
            (room / name).chmod(0o755)
        (room / 'give.path').write_bytes(os.fsencode(place / NAMES[k]))
        keys = [*KEYS['open'], 'wait 2500ms', 'expect DP-1.windows = 4', f'run {room}/silent', f'picture DP-1 {room}/refused-{k}.png', f'run {room}/give', 'key Return']
        words = f'our chooser, three files, {PLACES[k]} cannot be read: it waits, and gives all once that one opens'
        judge(words, ask(True, 'OpenFile', {'multiple': True, 'current_folder': str(place)}, {}, keys), [place / n for n in NAMES])
    place = folder_of_files(names=['only.txt'])
    (place / 'only.txt').chmod(0)
    got = ask(True, 'OpenFile', {'multiple': True, 'current_folder': str(place)}, {}, [*KEYS['open'], 'wait 2500ms', 'expect DP-1.windows = 4', 'key Escape'])
    check(got['code'] == 1 and not got['uris'] and not any(p.startswith(os.fsencode(place)) for p, _ in records().values()), 'our chooser, one file that cannot be read: nothing goes out, and the person can cancel', got)


def frontend():
    """The portal, Documents and the app without a desktop. The backend always gives the whole selection."""
    backend = backend_alone()
    order = [NAMES[2], NAMES[0], NAMES[1]]
    for sandboxed in (False, True):
        who = 'Flatpak' if sandboxed else 'host'
        place = folder_of_files()
        answer([place / n for n in order], writable=True)
        got = ask(sandboxed, 'OpenFile', {'multiple': True}, {'in place': True})
        judge(f'{who}, three files in the order of choosing', got, [place / n for n in order], sandboxed)
        check(pairs(order, place) == {show(n): f'app {k}' for k, n in enumerate(order)}, f'{who}: each file got the words for its own address', pairs(order, place))
        place = folder_of_files()
        answer([place / n for n in order], writable=False)
        got = ask(sandboxed, 'OpenFile', {'multiple': True}, {'in place': True})
        judge(f'{who}, three files, the backend says writable false', got, [place / n for n in order], sandboxed)
        check([a['in place'] for a in got['answers']] == (['EACCES'] * 3 if sandboxed else ['done'] * 3), f'{who}: writable false closes writing in a sandbox only', got['answers'])
    may_only_be_read(None)
    handed_over()
    for k in range(3):
        place = folder_of_files()
        (place / NAMES[k]).unlink()
        answer([place / n for n in NAMES], writable=True)
        judge(f'Flatpak, three files, {PLACES[k]} is gone', ask(True, 'OpenFile', {'multiple': True}, {}), [place / n for n in NAMES], spoiled=True)
    backend.kill()


def services(sandboxed, method):
    """Documents or the portal dies at each address, without a window."""
    backend = backend_alone()
    for unit in (DOCUMENTS, FRONTEND) if sandboxed else (DOCUMENTS,):
        for k in range(3):
            interrupted(unit, k, method, sandboxed, None)
    for k in range(3) if sandboxed and method == 'SaveFiles' else ():
        interrupted(FRONTEND, k, method, True, None, 'error=EIO')
    backend.kill()


def forgotten():
    """Each group begins without records, so that none counts those of the one before."""
    wake()
    for number in records():
        call('Delete', 's', number)
    until('no records', lambda: not records())


def positions(method):
    use('platelet')
    for unit in (DOCUMENTS, FRONTEND):
        for k in range(3):
            interrupted(unit, k, method, True, KEYS['open'] if method == 'OpenFile' else KEYS['first'])


def refusals():
    use('platelet')
    may_only_be_read(KEYS['open'])
    held_back()


if __name__ == '__main__':
    groups = [g for g in sys.argv[1:] if not g.startswith('--')]
    live = {'access': lambda: access(True), 'saving': lambda: saving(True), 'open': lambda: positions('OpenFile'), 'save': lambda: positions('SaveFiles'), 'refusals': refusals}
    known_groups = live | {'access-alone': lambda: access(False), 'saving-alone': lambda: saving(False), 'frontend': frontend, 'open-alone': lambda: services(True, 'OpenFile'), 'save-alone': lambda: services(True, 'SaveFiles'),
                           'host-alone': lambda: (services(False, 'OpenFile'), services(False, 'SaveFiles'))}
    if not groups or any(g not in known_groups for g in groups):
        sys.exit(__doc__)
    if sp.run(['systemd-detect-virt', '--quiet', '--vm']).returncode or os.getuid() or not Path('/etc/platelet-sandbox-trial').exists():
        sys.exit('trial: needs root and /etc/platelet-sandbox-trial in a virtual machine')
    # The person's programs read these from the root folder of the trial.
    shutil.copytree(HERE, '/opt/trial', ignore=shutil.ignore_patterns('__pycache__'))
    HERE = Path('/opt/trial')
    sp.run(['chmod', '-R', 'a+rX', HERE], check=True)
    for program in ('app.py', 'backend.py', 'make-apps.sh'):
        (HERE / program).chmod(0o755)
    sp.run([HERE / 'make-apps.sh', 'app', HERE / 'app.py'], check=True, stdout=sp.DEVNULL)
    routes = Path('/usr/share/xdg-desktop-portal/portals')
    for name in ('platelet', 'trial'):
        (routes / f'{name}.portal').write_text(f'[portal]\nDBusName=org.freedesktop.impl.portal.desktop.{name}\nInterfaces=org.freedesktop.impl.portal.FileChooser\n')
    if set(groups) & set(live):
        shutil.copytree(HERE / 'parts', '/opt/parts')
        Path('/usr/lib/platelet').mkdir(exist_ok=True)
        shutil.copy('/opt/parts/files', '/usr/lib/platelet/files')
    person = Person()
    person.login()
    for group in groups:
        began = time.monotonic()
        forgotten()
        known_groups[group]()
        print(f'{group}: {time.monotonic() - began:.0f} s', flush=True)
    print(f'trial: {len(faults)} failed, {len(lost)} selections shortened by the frontend')
    sys.exit(1 if faults or qualify and lost else 0)
