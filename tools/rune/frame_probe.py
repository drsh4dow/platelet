"""Print a replacement preferences/main.blood for a private test export.

It shows Settings' own header, password field, focus edge and scrollbar without its pages, and reports the window's
state and what the password field received in its title, which the client's Wayland trace shows.
"""
from pathlib import Path
import sys

source = Path("src/apps/preferences/main.blood").read_text()
runner = '    provide { ui.WindowHost } { ui.run("Settings", 600.0, 480.0, State.new(), draw, on) }'
if source.count(runner) != 1:
    raise SystemExit("review the Settings runner before preparing a frame trial")

trial = """
enum Pressed { Sign(Ask), Quit, Typed(ui.FieldChange), Entered }

struct Trial { frame: Frame = Frame {}, password: Secret = Secret {}, bar: ScrollBar = ScrollBar {}, entered: u64 = 0 }

fn trial_draw(t: Trial, mut v: ui.View<Pressed>) {
    let edge = v.style(focus_edge(ui.Style { bg: .Some(ink(LOOK.color.sunken)) }, ink(LOOK.color.rim), ui.Color.srgb(255, 0, 255, 1.0), 1.0))
    let window = v.style(ui.Style { bg: .Some(ink(LOOK.color.base)) })
    v.col("window", ui.Box { h: .Fill, style: window }) { mut v =>
        v.row("header", ui.Box { h: .Fixed(60.0), align: .Center, justify: .End, gap: 10.0, pad: ui.Insets.all(10.0) }) { mut v =>
            v.button_box("minimize", "Minimize", .Fixed(80.0), .Fixed(30.0), edge, .Sign(.Minimize))
            v.button_box("maximize", "Maximize", .Fixed(80.0), .Fixed(30.0), edge, .Sign(.Maximize))
            v.button_box("close", "Close", .Fixed(80.0), .Fixed(30.0), edge, .Quit)
        }
        secret(mut v, "password", "Password", t.password, ui.FieldSpec { style: edge }, { move change => Pressed.Typed(move change) }, { => Pressed.Entered })
        v.stack("page", ui.Box { h: .Fill }) { mut v =>
            v.scroll("area", ui.Box { h: .Fill }) { mut v =>
                for i in 0..40 { v.text("row $i", "Row $i", ui.StyleId.none()) }
            }
            t.bar.draw(mut v, ui.Color.srgb(0, 255, 0, 1.0))
        }
    }
}

fn trial_on(mut t: Trial, move pressed: Pressed, move cmds: ui.Cmds<Pressed>) -> ui.Cmds<Pressed> {
    match move pressed {
        .Sign(ask) => t.frame.ask(ask)
        .Quit => cmds.quit()
        .Typed(change) => t.password.apply(change)
        .Entered => { t.entered += 1 }
    }
    move cmds
}

fn frame_trial() -> u8 needs { ui.WindowHost } {
    let sh = ui.Window.open(600.0, 480.0, "Settings", .Dark, .Standard {})
    if !sh.is_open() { return 2 }
    defer sh.close()
    let scene = ui.Scene.new<Pressed>(600.0, 480.0)
    let t = Trial {}
    let root = ui.key("window")
    let area = root.child("page").child("area")
    let events = std.buf.filled<ui.engine.HostEvent>(32, ui.engine.HostEvent { kind: 0, mods: 0, a: 0, b: 0, t_ns: 0 })
    let (state, scrolled, entered) = (WindowState {}, 0.0f32, 0u64)
    while true {
        let kind = scene.step_host_with(t, mut sh, trial_draw)
        tell_private(sh, scene, [root.child("password")])
        // Presenting an unchanged frame would wake the loop again for its callback.
        if !(kind is .Idle) || sh.has_pending_submit() || sh.needs_active_disarm(scene.wants_frame()) {
            let _ = sh.present(mut scene, kind, scene.wants_frame())
        }
        t.bar.settle(mut scene, area)
        for i in 0..32u64 { events[i].kind = 0 }
        let into: [ui.engine.HostEvent] = std.buf.slice_mut<ui.engine.HostEvent>(mut events, 0, 32)
        if !sh.poll_inputs_with(if scene.wants_frame() { 16 } else { 2000 }, mut into, mut scene, mut t, ui.OutlineText {}, trial_draw, trial_on) { break }
        t.bar.follow(mut into, mut scene, area)
        t.frame.follow(into, mut scene, root.child("header"), sh)
        if t.frame.state != state {
            state = t.frame.state
            let _ = sh.set_title("TRIAL state active=${state.active} tiled=${state.tiled} maximized=${state.maximized} fullscreen=${state.fullscreen}")
        }
        if scene.scroll_of(area) != scrolled { scrolled = scene.scroll_of(area); let _ = sh.set_title("TRIAL scrolled=$scrolled") }
        if t.entered != entered {
            entered = t.entered
            let _ = sh.set_title("TRIAL password=${t.password.take().expose() == "secret"} preedit=${scene.eph.preedit.is_some()}")
            scene.invalidate()
        }
    }
    0
}
"""
sys.stdout.write(source.replace(runner, "    provide { ui.WindowHost } { frame_trial() }") + trial)
