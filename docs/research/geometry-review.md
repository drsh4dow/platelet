# Files and shell geometry review

Open [the standalone prototype](../../src/shell/widgets/geometry-prototype.html) locally. Use Actual size to judge pointer targets; a fitted preview scales them down. Select A, B or C, or use the arrows (Alt + arrow in a field). Compare the [proposed measurements and sources](platelet165-evidence.md). The Mocha palette and content are held constant.

Chromium, 960 and 420 logical units, each at normal and enlarged text. The narrow search placeholder is shortened; enlarged narrow search type is capped at 22. Files becomes two columns at 420, with Places under the folder name and secondary commands under More. Enlarged favorites wrap. The following checks apply individually to all three runs.

Check | A | B | C | Observed evidence
---|---|---|---|---
Decorative borders | Pass | Pass | Pass | No colored row rails. File selection covers the cell.
Redundant text | Pass | Pass | Pass | One location label in the toolbar; dimensions stay outside the desktop.
Nested dialogs | N/A | N/A | N/A | No dialogs. Launcher, quick controls and folder menu are exclusive.
Labels | Pass | Pass | Pass | Apps, Windows and Workspaces name browse destinations.
Remove extras | Pass | Pass | Pass | Empty bar center. Narrow toolbar moves sort and window controls to More.
Badges | Pass | Pass | Pass | No status labels. Stars are independent controls.
Stable positions | Pass | Pass | Pass | First result and quick row boxes unchanged after hover and secondary activation. Long results wrap; Files scrolls vertically.
Row ownership | Pass | Pass | Pass | Browser picking sampled icon, text, last primary pixel, exact join and far side. Clicked whitespace and secondary; Enter repeated secondary alone. Narrow Trash selection survived launcher search and return.
Product comparison | Pass | Pass | Pass | Dolphin keeps locations beside files. GNOME Files adapts its sidebar. Each sample keeps Places wide and exposes all locations by menu at 420. See product sources in evidence.
Loading | N/A | N/A | N/A | Synchronous local samples; no pending content.

This is a geometry simulation. Window commands, non-Files launches and detail actions report their recipient, without performing desktop operations. The overlay outlines active DOM controls; no native resize handles, display seams, input latency, assistive technology, physical target acquisition or native rendering were tested. Fit and actual-size views have different pointer distances. No design choice has been approved.