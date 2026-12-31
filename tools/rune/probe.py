"""Print a replacement for preferences/window.blood in a private copy of the workspace.

Only its end changes: Settings returns what its search field holds, so that engine.py can ask the
receiver itself without any text in a log.
"""
from pathlib import Path
import sys

source = Path("src/apps/preferences/window.blood").read_text()
end = """        for wish in frame.wishes() { scene.input_with(mut state, wish, draw, on); sleep = 0 }
    }
    0
}
"""
if source.count(end) != 1:
    raise SystemExit("review the end of the Settings window before preparing this trial")

sys.stdout.write(source.replace(end, end.replace("    0\n", """    let .Some(search) = state.search else { return 53 }
    if search.field.rev == 0 && search.field.value == "" { return 40 }
    if search.field.rev == 1 && search.field.value == "恨" { return 41 }
    52
""")))
