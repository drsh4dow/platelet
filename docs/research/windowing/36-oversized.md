# Reaching Save after the title bar leaves the screen

## Reports and precedents

In [OpenMandriva #1889, September 2016](https://github.com/OpenMandrivaAssociation/distribution/issues/1889), a 1024×600 netbook user reported missing Back, Next and Cancel buttons. Hiding the panel still left Create New User partly invisible. Their workaround was to hold Alt and drag upward with the left mouse button, moving the window at its existing scale. The [November 2017 follow-up in the same closed report](https://github.com/OpenMandrivaAssociation/distribution/issues/1889) distinguished success at 1366×768 from continued clipping at 1024×600.

Even 1366×768 failed for another application: [QLog 0.54.2 on Ubuntu 26.04, November 2026](https://github.com/foldynl/QLog/issues/1239). The installer reported a settings dialog that would neither resize nor expose Save and Cancel. The issue closed with a reference to platform requirements. These are individual reports; neither measures how often users discover a workaround.

[Xfwm’s move instructions](https://docs.xfce.org/xfce/xfwm4/getting-started) offer a mouse-only drag with either button on the title bar. [GNOME Help](https://help.gnome.org/users/gnome-help/stable/shell-windows-states.html.en) documents Super-drag anywhere and Alt+F7 followed by arrows, Enter to accept or Escape to restore. Neither guide promises enough travel to reveal every corner. Blindly tabbing to Save also assumes Tab advances focus: [GNOME’s keyboard guide](https://help.gnome.org/users/gnome-help/stable/keyboard-nav.html.en) identifies text areas that consume Tab and suggests Ctrl+Tab to escape.

## Implication for Platelet (inference)

A title-bar drag can strand its own handle above the display. Offer a visible mouse-only pan control anchored to the display, with repeated strokes at normal scale. While panning, suspend edge joins and swaps. Keep a keyboard move command independent of application focus traversal.

**Proposed test:** On a 1024×600 display, open a fixed 1400×1300 modal over two tiles. With a physical two-button mouse alone, reveal bottom-right Save, release and re-grab, then return to a top-left field. Repeat by keyboard from a Tab-consuming editor. Fail if any target stays unreachable, a tile moves, or navigation edits the field.
