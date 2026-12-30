"""Print a replacement preferences/main.blood for a private test export.

Only the runner changes. After close, return the Settings receiver state to
ime.py without writing drafts, composition events or command payloads to a log.
"""
from pathlib import Path
import sys

source = Path("src/apps/preferences/main.blood").read_text()
runner = '    provide { ui.WindowHost } { ui.run("Settings", 600.0, 480.0, State.new(), draw, on) }'
if source.count(runner) != 1:
    raise SystemExit("review the Settings runner before preparing an IME trial")

sys.stdout.write(source.replace(runner,'''    provide { ui.WindowHost } {
        let window = ui.Window.open(600.0, 480.0, "Settings", .Dark, .Standard {})
        if !window.is_open() { return 2 }
        defer window.close()
        let scene = ui.Scene.new<Message>(600.0, 480.0)
        let state = State.new()
        window.run_with(mut scene, mut state, 16, draw, on)
        if state.exclude.rev != 0 || state.exclude.value != "" { return 51 }
        if state.query.rev == 0 && state.query.value == "" && state.submissions == 0 { return 40 }
        if state.query.rev != 1 || state.query.value != "恨" { return 52 }
        if state.submissions == 0 && state.result is .None { return 41 }
        let .Some(result) = state.result else { return 53 }
        if result.term != "恨" || !result.keys.is_empty() { return 54 }
        if state.submissions == 1 { return 42 }
        if state.submissions == 2 { return 55 }
        return 56
    }'''))
