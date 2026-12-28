# Pop Shell: the third window and the cost of automatic placement

## Why automate?

The [Pop Shell design rationale (October 2024 revision)](https://github.com/pop-os/shell/blob/e25621e2595eb5235ecb1a41167d1324a2b2a297/README.md#L1-L55) explicitly concedes that GNOME half-tiling can work for a handful of apps. Its motivating case was keeping **more than two windows visible on one display** without repeatedly aligning and resizing them. On ultrawides, even half a screen could leave controls far apart. The authors wanted i3-like automation while retaining GNOME integration; an extension let people try it without installing a GNOME fork.

## What the user controlled

[Auto-tiling was opt-in](https://github.com/pop-os/shell/blob/e25621e2595eb5235ecb1a41167d1324a2b2a297/README.md#L160-L184). In that mode a new window split the focused window’s rectangle or joined the focused stack. Closing a window compressed the tree. For example, with an editor left and browser right, launching a terminal from the editor would subdivide the editor’s space. Putting the editor in a focused stack instead would add a tab to that group. Focus thus informed the *next insertion*.

[Keyboard management had different commit rules](https://github.com/pop-os/shell/blob/e25621e2595eb5235ecb1a41167d1324a2b2a297/README.md#L118-L136). In floating mode, direction keys moved a proposed rectangle on a grid. In auto-tiling they resized immediately. A swap still showed an overlay: Ctrl plus direction selected the other window and Return committed. A visible preview therefore depended on both mode and operation.

## What changed in COSMIC?

[Pop!_OS 24.04’s COSMIC guide](https://system76.com/support/pop-cosmic-keyboard-shortcuts/) scopes Super+Y to the current workspace, retains Super+G for individual floating, and lets users select larger tree groups. [The compositor also supports global policy](https://github.com/pop-os/cosmic-comp/blob/2b5c481f8bd4ad8d6b9cce6a8c2e6837204a544d/src/shell/mod.rs#L1505-L1536). Workspace scope lets a tiled project coexist with a floating workspace. These sources document capabilities; they establish neither why System76 chose that scope nor how often users preferred it.

**Platelet inference.** Dragging two windows together expresses a layout choice for that pair. Treating it as permission to split either window on every launch could undermine the very arrangement the user made.

**Proposed test.** After participants tile an editor and browser, ask them to predict where a calculator will open, then consult it briefly. Repeat with a terminal needed alongside both apps. Compare floating launches against automatic splits, recording prediction errors and corrective drags separately. Fewer errors and corrections with automatic splits in both tasks would challenge floating by default.
