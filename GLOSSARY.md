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

**Service**:
A named set of operations that Platelet's code can require without knowing who carries them out. The **compositor** reaches monitors, input and apps only through services.
_Avoid_: Port, interface, daemon

**Layer**:
One way to carry out a **service**, including its setup and cleanup. A service can have several, such as a live one and a simulated one.
_Avoid_: Adapter, implementation, handler, backend

**Hardware layer**:
An image that the display hardware places on a monitor by itself. **Direct display** puts a window's own image in one. It has nothing to do with a **layer**.
_Avoid_: Layer, plane, overlay

**Route**:
How a picture gets from the GPU that draws it to the graphics card that its monitor is plugged into. It is drawn straight where the card reads it, copied there by the drawing GPU, read into a local image by the monitor's GPU, or drawn locally. When one is refused, the next one takes over.
_Avoid_: Path, PRIME, offload

**Lookout**:
The thread that waits for one GPU, so that the thread that draws on it never has to. It rings that thread's bell whenever the GPU is done with something, and sleeps while nothing is drawn.
_Avoid_: Waiter, watcher, fence thread

**Drawing ahead**:
Drawing a monitor's next picture while the one before it is still on its way to the screen. It gives a slow GPU a second refresh of time, and shows every picture one refresh later.
_Avoid_: Triple buffering, prerendering

**Display submission**:
One request from the **compositor** to show a picture on a particular monitor. Showing the same image again is a new submission, even if the monitor reports the same refresh number.
_Avoid_: Flip, refresh, kernel attempt
