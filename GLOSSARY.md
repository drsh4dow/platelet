# Platelet

Platelet is a Wayland desktop environment for people who prefer tiling, floating, or a mix of both.

## Language

**Tiled window**:
A window whose position and size follow a shared layout. Making room for one tiled window can move or resize others.
_Avoid_: Snapped window

**Floating window**:
A window with its own position and size that can overlap other windows. Moving it leaves the layout of **tiled windows** intact.
_Avoid_: Normal window, always-on-top window

**Snapped window**:
A **floating window** that a person dragged to an edge or corner of a monitor, so that it fills that half or quarter. It has no neighbours to resize and keeps its earlier size for when it is pulled away.
_Avoid_: Tiled window, docked window

**Window trim**:
What Platelet draws around the picture of a **floating window**: round corners, a thin line and two soft shadows, or only the shadows if the app rounds its own corners. It belongs to the desktop, never to the window's own picture, and nobody can click it.
_Avoid_: Decoration, border, frame

**Tile line**:
The one thin line where two **tiled windows** meet. It lies inside the left or upper one, and there is none at the edge of the monitor or beside the bar.
_Avoid_: Gap, gutter

**Snap area**:
The half or quarter of a monitor, or at the top edge all of it, clear of panels, that a window would fill if the person let go of it now. It is marked under that window and over all others for as long as that is so.
_Avoid_: Drop zone, preview window

**Desktop layout**:
The one saved choice of how windows are placed on every **workspace**, floating or tiling. A window that a person switched alone keeps its own placement.
_Avoid_: Desktop mode, workspace layout

**Session choice**:
Whether a person floated or tiled one window with Super+T or its menu. It goes before the window's **exception** and the **desktop layout** until the person switches back or the window closes.
_Avoid_: Override, sticky state

**Exception**:
What a person set in the menu of one window: always float or always tile. It goes before the **desktop layout** and ends when the window closes. Other windows of the same app are not affected.
_Avoid_: Rule, app rule

**Maximized window**:
A window that has all the room that panels leave on its monitor. Its tile or its place as a **floating window** stays reserved until it is restored.
_Avoid_: Fullscreen window

**Layout**:
The rule that turns the **splits** of a workspace into a place for each **tiled window**.
_Avoid_: Tiling mode

**Split**:
Room shared by two sides, next to each other or on top of each other. Each side is a **tiled window** or another split.
_Avoid_: Container, node

**Workspace**:
A set of windows you can switch to together on one monitor. It is empty when its last window leaves, including through minimization.
_Avoid_: Virtual desktop, desktop

**Workspace lifetime**:
The identity Core assigns to a **workspace** until it disappears. Moving or renumbering preserves it. Reusing a slot starts another lifetime. A numbered shortcut selects the current occupant.

**Guest**:
A **workspace** temporarily hosted by another monitor while its home monitor is unplugged. Its temporary number can differ from its home number.
_Avoid_: Orphan, moved workspace

**Paused typing**:
What a person types when the window they typed in left the screen with its monitor. No app hears it until they choose a window or start a program, also once the monitor is back.
_Avoid_: Lost focus, orphaned input

**Workspace overflow**:
**Guests** beyond the ten numbered slots on a monitor. They keep their home labels and can be selected by **workspace lifetime**.

**Workspace card**:
The card at the bottom of a monitor that shows its workspaces for a moment after it switched to another one, whatever caused the switch. It never takes keys or clicks.
_Avoid_: Workspace popup, workspace OSD

**Minimized window**:
A window set aside in the **inventory**. Restoring it brings it to the **workspace** where you invoked the restore.
_Avoid_: Covered window

**Twin windows**:
Windows of one app with the same title on one **workspace**. The launcher shows which part of the workspace each one takes.
_Avoid_: Duplicate, copy

**Inventory entry**:
One stay of a **minimized window** in **Inventory**. Restoring and minimizing the same window creates a new entry.
_Avoid_: Window ID, icon

**Inventory**:
The desktop-wide collection of **minimized windows**. They belong to no **workspace** until restored.
_Avoid_: Hidden workspace

**Inventory strip**:
The icons of all **minimized windows** on every bar, the one that left first in front. Three dots at its end stand for those without room and open a menu.
_Avoid_: Taskbar, dock

**Shared window**:
The one window a person agreed to show in another app. The app gets that window alone, without what covers it, until the person stops, the window closes or the session locks.
_Avoid_: Screencast, capture

**Monitor in use**:
The monitor that a workspace number and a new window go to: the one a person last went to, by mouse or keyboard. From the start of the session until they do something or a window opens, it is the leftmost one, whichever graphics card is ready first.
_Avoid_: Active output, focused monitor

**Captured mouse**:
A mouse that a game holds in one place or inside a part of its window. Super+Escape always gives it back to the person, together with shortcuts that the app holds. The game gets it again when the person clicks on it.
_Avoid_: Pointer lock, grab

**Compositor**:
The part of Platelet that owns the screen, input and windows. The session lasts as long as it does.
_Avoid_: Window manager, display server

**Clipboard owner**:
The app that supplies the current selection when another app pastes. Wayland and X11 apps share one clipboard, so it can be either. It can offer several formats for the same selection. Closing the owner clears the selection.

**Compositor turn**:
One round in which the **compositor** handles a bounded batch of ready work and decides what changes. Several turns can pass between pictures on a monitor.
_Avoid_: Frame, refresh

**Surface**:
A rectangle that an app draws into and changes all at once. A window has at least one, and so do menus and mouse cursors.
_Avoid_: Window, buffer

**Scene graph**:
The relationships between the **surfaces**, decorations and effects on a monitor across successive pictures. They tell the **compositor** what a change can affect, even through a translucent window.
_Avoid_: Frame, window list

**Damage**:
The regions of an image that may need redrawing. Two images used in turn on a monitor can have different damage because they last showed different pictures.
_Avoid_: Changed pixels, window size

**Target refresh**:
The refresh of a particular monitor at which a new picture is intended to appear.
_Avoid_: Refresh rate, frame rate

**Panel sleep**:
What a laptop's own screen does when nothing on it changes for a moment: it shows a copy that it keeps, and its graphics card rests. People see no difference, but the next picture comes later, so Platelet wakes the panel when they press something.
_Avoid_: Screen off, standby

**Latest safe start**:
The latest time the **compositor** estimates it can begin the remaining work and still meet the **target refresh**, allowing for uncertainty.
_Avoid_: Presentation time

**Tested terminal**:
A terminal that delivered literal arguments and the requested folder to a real child, started in one known way. WezTerm comes first and then Foot, unless a preference says otherwise. It stays one after an update. Platelet opens shells and terminal apps only in one of these. A preference picks among them and can't add one.
_Avoid_: Default terminal, supported emulator

**Terminal report**:
What the desktop tells Settings about its choice at one moment: the **tested terminal** that would open, which named one was passed over and why, and which installed ones refuse the way they are started. Asking for it changes nothing.
_Avoid_: Terminal status, detection result

**Shell**:
The part of Platelet that people see around their windows: bar, launcher, notifications, on-screen displays and lock screen. Settings and Files are apps of their own. It can restart without closing any window.
_Avoid_: Panel, desktop environment

**Quick controls**:
The part of the **shell** where people can change common settings, such as volume, without opening Settings.

**Charge limit**:
How full a laptop's battery is allowed to get while it stays plugged in, so that it lasts more years. The firmware sets the percentage, and a person can only turn it on or off.
_Avoid_: Charge threshold, battery care

**Power mode**:
One of up to three ways for the computer to trade speed for energy: saver, balanced and performance.
_Avoid_: Power profile, governor

**Second press**:
What the **quick controls** wait for before they sign out, restart or shut down. The first press only asks, for three seconds.
_Avoid_: Confirmation dialog

**Launcher**:
The part of the **shell** where people can start apps, find windows and switch workspaces.
_Avoid_: Menu, run dialog, application grid

**Launcher backdrop**:
Everything behind the **launcher** or a prompt, drawn soft, even and dark, so that the bar and the panel stand out on any picture.
_Avoid_: Scrim, veil, overlay

**Tip**:
The small panel with the name of a sign on the bar, which shows while the pointer rests on it.
_Avoid_: Tooltip, hint

**App tray**:
The icons at the left of the bar's own signs, one for each app that offers one. It never opens an app by itself, and an app that is gone leaves it.
_Avoid_: System tray, indicator area, applet

**Attention dot**:
The small dot on an icon in the **app tray** while that app wants a person to look at it.
_Avoid_: Badge, counter

**Favorite**:
An app that a person keeps on the first page of the **launcher**, in an order of their own. While the app isn't installed, its favorite keeps its place and starts nothing.
_Avoid_: Pinned app, bookmark

**Selection**:
The files that a window or a chooser acts on, each known by its name and by what its disk calls it. Another file that takes the name is not selected. The place of the keyboard can be beside it.
_Avoid_: Highlight, picked rows

**Handoff**:
Files that go to one installed app because a person asked for it. The desktop looks up the app and starts it. Each file ends as handed over, not sent, or uncertain, and nobody sends an uncertain one again without a person.
_Avoid_: Launch request, open command

**Activation token**:
A word that the desktop gives a program for what a person just did. Whoever brings it back first may bring one window forward. It ends with the next press or after a few seconds.
_Avoid_: Startup ID, focus permission

**App entry**:
What an installed app says of itself in its desktop file: its name, its icon, how it starts and how it takes files. The launcher, the shell and the desktop read it by the same rules.
_Avoid_: Launcher item, desktop entry parser

**Default app**:
The app that opens a type of file when a person doesn't pick one. The lists of the person and the system name it, and an installed app stands in when they don't.
_Avoid_: Handler, preferred application

**Web choice**:
The one app for http and https links and web pages. It changes all three or none.
_Avoid_: Default browser, link handler

**Category**:
Types of files that a person can give to one **default app** together: images, audio or videos. An **individual choice** stays when its category changes.
_Avoid_: File group, bulk association

**Individual choice**:
A **default app** that a person chose for one type of file, even if the **category** would name the same one.
_Avoid_: Override, exception

**Early keys**:
What a person types between calling the **launcher** and the moment its panel has the keyboard. The launcher gets them, and no window does.
_Avoid_: Type-ahead, key buffer

**Direct display**:
Showing a window's own image on a monitor without the **compositor** redrawing it. A fullscreen game uses it whenever the hardware allows.
_Avoid_: Direct scanout, bypass, unredirect

**Scratchpad**:
A hidden **workspace** that a key shows over the current one.
_Avoid_: Special workspace, dropdown

**Action**:
Something a person can do with the desktop, such as focusing a window. Keys, the `platelet` command and the **shell** all name the same actions.
_Avoid_: Command, dispatcher

**Desktop policy**:
A rule for choosing among allowed outcomes, such as where to place a new window or which **action** a swipe requests.
_Avoid_: Plugin, script

**Chord**:
A key or mouse button together with the modifiers held for it, such as Super+Shift+Q.
_Avoid_: Shortcut, hotkey, combo

**Shortcut**:
An action of the desktop that a person can start with a **chord**. It can have none. No two shortcuts share a chord.

**Key recording**:
The time from a click on a **shortcut** in Settings until its new chord is chosen. The desktop holds its own shortcuts back for that one window while it has the keyboard, so the window hears them as any app hears keys.

**Session coordinator**:
The part of the desktop that keeps track of preference changes and app launch outcomes across **shell** restarts.
_Avoid_: Shell, compositor

**Unsaved choice**:
A preference that a person changed while the settings file had a mistake or could not be written. The desktop uses it until they sign out. It is saved only when they ask for that. If the repaired file says something else than when they chose, the file wins and the person keeps one of the two.
_Avoid_: Draft, override, temporary setting

**Working settings**:
A copy of the last settings file without a mistake. A login that finds a mistake in the file starts with this copy, or with the defaults if there is none.
_Avoid_: Backup, last known good

**Preference proposal**:
A change to one preference that a control such as Settings asks for, together with what the control showed at that time. The desktop refuses it if that preference has changed since, so nobody's newer choice is lost.
_Avoid_: Draft edit, patch

**Login session**:
One person's stay at one screen and keyboard, from logging in to logging out, as systemd-logind records it. The **compositor** takes over the display on its behalf.
_Avoid_: Seat, user session

**Kept programs**:
The version of the desktop, its helpers, Files and Settings that a login began with. It runs them until it ends, also after an update. The next login takes the new ones.
_Avoid_: Retained set, snapshot, cache

**Login screen**:
What people see before a session starts. It exits once the session is running. The **shell**'s lock screen is something else: it guards a session that is already running.
_Avoid_: Greeter, display manager

**Attempt**:
One password check, from starting the program that asks PAM to its one outcome. Attempts are numbered, and only a yes to the newest one unlocks the session.
_Avoid_: Try, authentication

**Password agent**:
The program of others that opens a window when an app needs the admin password. Platelet starts one with the session, unless the person has their own, and never sees what is typed there. It has nothing to do with the lock.
_Avoid_: Polkit agent, authentication agent

**Service**:
A named set of operations that Platelet's code can require without knowing who carries them out. The **compositor** reaches monitors, input and apps only through services.
_Avoid_: Port, interface, daemon

**Layer**:
One way to carry out a **service**, including its setup and cleanup. A service can have several, such as a live one and a simulated one.
_Avoid_: Adapter, implementation, handler, backend

**Session trace**:
An ordered account of what the desktop observed and decided, with the timing of each event. It can describe why a picture was late without containing the picture.
_Avoid_: Screen recording, video

**Replay**:
Running the desktop decisions again from the observations in a **session trace** and comparing the results with the original decisions.
_Avoid_: Video playback

**Simulated day**:
Eight awake hours of one session on a clock that exists only in memory, made from a seed. The compositor, the shell and Files are the real ones, and everything around them is simulated. Suspension is not part of the eight hours.
_Avoid_: Soak test, stress test

**Chapter**:
One piece of work in a **simulated day**, such as putting a window away and bringing it back. It ends when its result can be seen, and leaves the desk as it found it.
_Avoid_: Step, scenario

**Checkpoint**:
A moment of a **simulated day** when nothing is under way, at which everything that the desktop holds is counted. With the same windows open, every checkpoint has the same **holdings**.
_Avoid_: Snapshot

**Holding**:
How much of one kind of thing an app, the shell, a monitor or the desktop has at a **checkpoint**, such as descriptors, textures or **display reads**. It belongs to one generation of its owner, so what an earlier shell left behind can be told from what the new one has.
_Avoid_: Resource usage

**Chosen day**:
A **simulated day** whose seed comes from the source and its configuration, so that other code lives other days. It is lived besides the one day that is always the same.
_Avoid_: Random seed, fuzz run

**Regression**:
A failure of a **simulated day**, kept as the shortest day that was found to fail for the same reason and about the same app or resource.
_Avoid_: Repro, minimized case

**Hardware layer**:
An image that the display hardware places on a monitor by itself. **Direct display** puts a window's own image in one. It has nothing to do with a **layer**.
_Avoid_: Layer, plane, overlay

**Virtual monitor**:
A monitor that exists only in memory. It takes pictures at its refresh rate as a real one does, and `diagnostics --headless` runs on it.
_Avoid_: Headless output, fake monitor

**Drawing deadline**:
The latest time to start work on a changed picture for its target refresh. Each monitor estimates its own deadline.

**Frame callback**:
An app's request to hear when it can draw again. A covered window on the shown workspace can still get one. A window on a hidden workspace waits.

**Presentation feedback**:
What an app hears about a particular commit: when it reached a monitor, or that it was discarded.

**Stretch**:
A part of a `diagnostics --headless` script that is measured on its own.
_Avoid_: Phase, section, span

**Scene**:
Everything one monitor shows at one moment, as a list of items from back to front. The **compositor** decides it, and drawing it takes no further decisions.
_Avoid_: Frame, render list, scene graph

**Texture**:
An app's picture that a graphics card can draw. It is a copy of the app's memory, or the app's own image.
_Avoid_: Surface, buffer

**Second card**:
The graphics card that doesn't draw the desktop, in a computer with two. People see its maker, as in "Apps on NVIDIA".
_Avoid_: Discrete GPU, dGPU, offload

**X server for games**:
A second Xwayland beside the usual one, for the X11 apps that run on the **second card**. It starts with the first of them and ends shortly after the last. A computer with one graphics card never has it.
_Avoid_: Game server, second Xwayland

**Speaker**:
Anything that plays the computer's sound, such as built-in speakers, headphones or a monitor.
_Avoid_: Output, sink

**Microphone**:
Anything that records sound for the computer.
_Avoid_: Input, source

**Device**:
One **speaker**, **microphone** or other thing that a person can change, for as long as it stays connected. When it comes back it is another device, also under the same name.
_Avoid_: Peripheral, node

**Light**:
What makes one monitor bright, for as long as it stays connected. The kernel says how bright it is, and only the login service may change it. Another monitor brings another light, also under the same name.
_Avoid_: Lamp, panel

**Pending**:
Asked for by a person, and not yet shown by the service that has to do it. The new value stands beside the old one until the service shows it, refuses it or takes too long.
_Avoid_: Optimistic, in flight

**Keymap**:
The text that tells apps what every key means. Platelet has one, made ahead of time.
_Avoid_: Keyboard layout, key table

**Modifier**:
Something like Shift or Caps Lock that changes what other keys mean. It is held while its key is down, and locked if it stays on afterwards.
_Avoid_: Modifier key, for what the key turns on

**Swipe**:
Three or more fingers that move together over the touchpad. Two fingers scroll.
_Avoid_: Gesture

**Palm**:
A touch that does nothing until it is lifted, such as the side of a hand or a thumb that rests on the touchpad.
_Avoid_: Accidental touch

**Display layout**:
The turn, scale, resolution and refresh rate of every monitor, and their order from left to right.
_Avoid_: Layout, display configuration

**Display trial**:
The 15 seconds in which a person can keep a new **display layout** as a whole. Without a Keep, the last confirmed one returns. Lock, suspension and a restarted shell neither pause nor extend it. A layout that nobody kept is not tried again by itself, also after a login.
_Avoid_: Confirmation, preview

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

**Display read**:
The time during which a monitor may still be reading an app's image for an accepted **display submission**. Several submissions can use the same storage, each with its own read.

**Screenshot**:
A still image of one monitor, a region on that monitor or one isolated window. A region uses upright pixels after monitor rotation. A window includes only its own content, even when another window covers it.

**Integration picture**:
One still image that an integration asked for: a monitor, a region on one monitor or one window, also a covered one or one on no monitor. The integration gets it only if nothing interrupted its access and the monitor or window is still the same. The question and sharing panels and the screenshot picker are never on it.
_Avoid_: Agent screenshot, inspection, recording

**Pairing**:
A named link between a local integration and one account. Platelet checks the integration’s credential on each connection and remembers the person’s approval across logins until they revoke it.

**Harness**:
A program that runs AI agents, such as OpenCode. Settings adds one entry to its own settings, so that it starts Platelet’s bridge. A **pairing** then stands for all its agents, projects and plugins.
_Avoid_: Client, provider, agent app

**Interruption**:
Anything that stops every integration at once: a lock, a pause, no monitor, a new or lost shell, or logout. The **compositor** numbers them. Connections and approvals outlive one, but work that began before it never resumes. Integrations may act again once it is over and the shell’s disconnect control works, even while a fullscreen window hides the bar.
_Avoid_: Suspension, pause

**Input gesture**:
One pointer or keyboard action of an integration, such as a drag or a typed text, until every key and button it pressed is up. All integrations share one line of them. Conflicting input from the person ends the current one at once.
_Avoid_: Macro, automation, synthetic input

**Disconnect**:
To end all connections of one **pairing** and refuse new ones until a person resumes it, even across logins. Revoking also forgets the approval.
_Avoid_: Block, kick, revoke

**Acting**:
What an integration is while it reads or changes the desktop, and for two seconds after that.
_Avoid_: Working, busy, active

**Sight**:
One window as an integration last saw it: its identity, workspace, place and state. An action on a window that has changed since is refused, and the integration has to look again.
_Avoid_: Handle, snapshot, window ID

**App control**:
A button, field, list or text inside a window, as its app describes it on the accessibility bus. An integration names one by its place there and a mark of its role and name. Once either changed, or it is in another window, the name is stale.
_Avoid_: Widget, element, node

**Screen reader**:
A program that says aloud what is on the screen and what changes there. The **shell** and our apps tell it about their controls while one is on, and only the lock while the session is locked. A remark is news that it reads out although the keyboard is elsewhere.
_Avoid_: Assistive technology, accessibility client

**File chooser**:
The window in which a person picks files for an app that asked through the desktop portal, or a folder and a name for a file that the app will write. The chooser itself never writes that file. The **shell** starts it for one **chooser request** and passes on the answer. It belongs to the app's window if the request named one. Otherwise it comes as any other new window does.
_Avoid_: File picker, file dialog

**Batch save**:
Several files that an app writes into one folder under names of its own. A person chooses the folder in a **file chooser**, and says for each name that is taken whether the file there may be replaced. Otherwise that file gets the next free name. The app hears one address for each name, in its own order, or none at all.
_Avoid_: Multi-save, bulk save

**Chooser request**:
One app's wish for a **file chooser**, from its arrival to its single answer. Requests for the same window wait in one line, and the rest don't wait for each other. None outlives a lock, a suspend, the shell or the bus.
_Avoid_: Portal session, job

**Document record**:
What the desktop's document service remembers about one file or folder that a sandboxed app may use: its place on the disk, the app and its rights. The app reaches the file only by an address made from that record. It outlives the app and a login, until somebody takes it back.
_Avoid_: Grant, export, permission entry

**Engine**:
The program that turns keys into text for languages that need more than one key per character. It reaches Platelet over a private connection that no app can open.
_Avoid_: IME, input method, IM

**Composition**:
Text an **engine** shows in a field before it is final. Accepting inserts it once. Cancelling removes it and leaves the field as it was.
_Avoid_: Preedit, marked text

**Candidates**:
The choices an **engine** offers for a **composition**, shown beside the text caret.
_Avoid_: Suggestions, completions, input popup

**Place**:
A folder that people start from in Files: their home folder and the folders in it that have a fixed purpose, a mounted drive, or the Trash. A folder counts as in the nearest place above it.
_Avoid_: Bookmark, shortcut, volume

**Trash**:
Where things wait that a person threw away in Files. The home folder has one and each other drive can have its own, in the layout that all Linux desktops share. Files shows them as one place. A thing goes back with **Restore**.
_Avoid_: Bin, recycle bin, wastebasket

**Delete for good**:
Takes something away so that nothing can bring it back. Files does it only after a question that has Cancel chosen.
_Avoid_: Erase, purge, permanently delete

**File label**:
The readable form of a file's name. The name itself is bytes that need not be text, so two files can have the same label. Platelet shows labels and finds files only by name.
_Avoid_: Display name, title

**Reading**:
One request for what is in a folder, from its start to its single end. What it tells is a hint about that moment and never a permission to change a file. After a person goes elsewhere, nothing of an older reading shows.
_Avoid_: Scan, listing, snapshot

**Followed folder**:
A folder whose **reading** goes on after everything in it was told, with what changes there. The system can lose changes, and then all of it is told again while the old rows stay usable. If it can't be followed, Files says that it is not updating.
_Avoid_: Watched folder, live folder, subscription

**Look-up**:
The question where a typed or pasted path leads, asked before a window goes there. A mistake is told in the field and changes nothing else.
_Avoid_: Validation, resolution

**Eject**:
To let go of a mounted drive so that it can be pulled out: everything is written, and all drives on the same device go together. Files does it only after a click on the drive's sign, and never by force.
_Avoid_: Unmount, safely remove, detach

**Transfer**:
One order to copy or **move** files into a folder, from the moment it is given until a person takes it off the list. A single process per login makes them one after the other. It goes on without the window that ordered it.
_Avoid_: Operation, job, task

**Move**:
A **transfer** whose originals go. Each goes only after its copy is whole, flushed and confirmed by the drive. If that can't be shown, both stay. On one drive nothing is copied: the file only gets another place.
_Avoid_: Cut and paste, relocate

**Cut**:
To mark files for a **move**. They stay where they are, and look pale, until a person pastes them somewhere or copies something else.
_Avoid_: Remove, clip

**Journal**:
What is written down of one **transfer** while it runs: the order, which drives it was for, and what is done. It is still there after a crash or the next login, so the transfer can go on when a person says so. Once the transfer is over, its journal stays until the login ends, for an **undo of a transfer**.
_Avoid_: Log, checkpoint, mark

**Undo of a transfer**:
Takes back what one **transfer** did in this login. After a copy, the copies go to the Trash as they are by then, and nothing touches the originals. After a move, originals come back before copies go, and whatever somebody changed since stays and is named. Old versions come back out of the Trash.
_Avoid_: Revert, roll back

**Item**:
A file, folder or link that a transfer handles. A folder counts as one, and everything in it counts too.
_Avoid_: Entry, object

**Taken name**:
An **item** whose name something in the folder has already. It waits, while the others go on, until a person says what becomes of it: **Keep both**, **Merge** for two folders, **Replace** for two files, or **Skip**.
_Avoid_: Conflict, collision, duplicate

**Replace**:
To put a new version in the place of an old one. The old one goes to the **Trash** once the new one is whole. Where there is none, it goes only after a second question that has Cancel chosen.
_Avoid_: Overwrite

**Part**:
A copy that isn't whole yet. It has a name that no person gives, or the final one on a drive that has no second names for files.
_Avoid_: Temporary file, partial

**Wi-Fi network**:
All access points in reach with one name and one kind of protection. People join it, not one of its access points.
_Avoid_: SSID, access point, hotspot

**Saved network**:
A **Wi-Fi network** whose password the computer remembers. It becomes one only once joining it worked, and stops being one when a person forgets it.
_Avoid_: Known network, connection profile

**Paired device**:
A Bluetooth device that the computer may connect without asking again. It stays one until a person or the device's own menu ends that, connected or not.
_Avoid_: Known device, bonded device, trusted device

**Nearby device**:
A Bluetooth device in reach that the computer is not paired with. It is only looked for while a person looks at the list.
_Avoid_: Discovered device, scan result
