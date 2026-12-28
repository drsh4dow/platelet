# A toast can release the game pointer without joining the tiles

## Evidence

On Hyprland 0.56.2, a player reported that a swaync notification on the fullscreen game's monitor released pointer lock, letting camera motion carry the cursor onto the neighboring monitor. A hidden scrolling workspace on the game's output mattered: switching those workspaces to dwindle and reloading prevented the failure. Even an invisible bottom-layer surface triggered it before a local patch; afterward both probes preserved lock ([closed issue #16326](https://github.com/hyprwm/Hyprland/issues/16326)). A [separate December 2026 report, closed](https://github.com/hyprwm/Hyprland/issues/17339), describes intermittent escapes across displays with different resolutions and refresh rates. It establishes no shared cause.

Three distinctions matter:

- **Attention versus activation.** A Telegram message reportedly exposed i3bar ([2021, closed](https://github.com/i3/i3/issues/4395)). In a separate KDE notification report, i3 focus ended up on the window beneath the expired popup ([2018, closed](https://github.com/i3/i3/issues/3507)). Check dismissal as well as arrival.
- **Call controls versus typing.** A Zoom user lost Alt shortcuts during fullscreen sharing and needed two or three clicks through an animated menu ([i3, 2020, closed](https://github.com/i3/i3/issues/4178)). This describes lost access; it doesn't establish which component handled the keys.
- **Placement versus focus.** [Niri's default configuration at d6754e6](https://github.com/YaLTeR/niri/blob/d6754e6ceac9fcbb19c7fd573799d457400b2a3e/resources/default-config.kdl#L326-L333) floats Firefox picture-in-picture by app ID and exact title. That rule specifies no focus behavior.

These are individual reports and one configuration example. Closure alone doesn't establish a shipped fix.

## Platelet inference and proposed test

Keep passive alerts, compact call controls and PiP outside the split tree. Appearance and expiry should preserve keyboard destination and active pointer lock. Provide an explicit way to leave capture and select a call or reply field; don't redirect typing merely because controls appeared.

Run a fullscreen mouse-look game beside a slower, lower-resolution display with two tiles and floating PiP. With a populated hidden workspace, deliver and expire a chat alert and incoming call. Fail if camera motion escapes, either tile resizes, or keystrokes reach chat. Then explicitly release capture and select Reply. Fail if the game still receives typed text or the PiP moves.
