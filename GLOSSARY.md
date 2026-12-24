# Platelet

Platelet is a Wayland desktop environment for people who prefer tiling, floating, or a mix of both.

## Language

**Tiled window**:
A window whose position and size follow a shared layout. Making room for one tiled window can move or resize others.
_Avoid_: Snapped window

**Floating window**:
A window with its own position and size that can overlap other windows. Moving it leaves the layout of **tiled windows** intact.
_Avoid_: Normal window, always-on-top window

**Workspace**:
A set of windows shown together on one monitor. Each workspace is tiling or floating, which decides how new windows open in it; any window can still be switched individually.
_Avoid_: Virtual desktop, desktop

**Compositor**:
The part of Platelet that owns the screen, input and windows. The session lasts as long as it does.
_Avoid_: Window manager, display server

**Shell**:
The part of Platelet that people see around their windows: bar, launcher, notifications, on-screen displays, lock screen and settings. It can restart without closing any window.
_Avoid_: Panel, desktop environment

**Direct display**:
Showing a window's own image on a monitor without the **compositor** redrawing it. A fullscreen game uses it whenever the hardware allows.
_Avoid_: Direct scanout, bypass, unredirect

**Scratchpad**:
A hidden **workspace** that a key shows over the current one.
_Avoid_: Special workspace, dropdown

**Login session**:
One person's stay at one screen and keyboard, from logging in to logging out, as systemd-logind records it. The **compositor** takes over the display on its behalf.
_Avoid_: Seat, user session

**Login screen**:
What people see before a session starts. It exits once the session is running. The **shell**'s lock screen is something else: it guards a session that is already running.
_Avoid_: Greeter, display manager
