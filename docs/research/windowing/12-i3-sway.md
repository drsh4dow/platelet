# When a neighbor’s near edge means “stay here”

**Evidence:** Release manuals and implementation code for i3 4.24 and Sway 1.11. These establish behavior; neither measures how easily newcomers predict it.

In [i3’s drag guide](https://github.com/i3/i3/blob/4.24/docs/userguide#L208-L242), indicators precede release. A center drop moves as if to a mark; swapping requires holding the swap modifier (default Shift) **before starting**. A side inserts a sibling. Dropping below a member of a horizontal row creates a vertical split, but closer to a shared outer border the target can be the parent instead. A [key press requests reversion](https://github.com/i3/i3/blob/4.24/src/drag.c#L65-L76), which [aborts the tiled drop](https://github.com/i3/i3/blob/4.24/src/tiling_drag.c#L320-L331).

Sway [checks distance to the nearest edge](https://github.com/swaywm/sway/blob/1.11/sway/input/seatop_move_tiling.c#L265-L303) for a view: the band is 30% of the shorter content dimension. The [commit logic](https://github.com/swaywm/sway/blob/1.11/sway/input/seatop_move_tiling.c#L338-L370) swaps on a center hit, inserts on an edge, and splits when the parent axis conflicts. Titlebars have separate rules: Sway [shifts adjacent insertion regions](https://github.com/swaywm/sway/blob/1.11/sway/input/seatop_move_tiling.c#L91-L104) because dropping just before the next sibling would leave the order unchanged. It [clears the target over the source titlebar](https://github.com/swaywm/sway/blob/1.11/sway/input/seatop_move_tiling.c#L206-L218) to allow cancellation.

**Keyboard parity:** [Sway’s sample bindings](https://github.com/swaywm/sway/blob/1.11/config.in#L103-L111) send Mod+Shift+arrow to directional move. Its [explicit swap command](https://github.com/swaywm/sway/blob/1.11/sway/sway.5.scd#L363-L367) takes an ID or mark. The shortcut alone gives no guarantee of pointer-equivalent exchange.

**Inference for Platelet:** Two tiles conceal ambiguity: inserting A after B looks like swapping them. Preview both destinations for exchange and show a divider for insertion.

**Proposed test:** Start with A left of a column containing B above C. Drag A to B’s left side, then repeat from reset with Mod+Shift+Right targeting B. If both promise swap, both must leave B left and A above C, preserving the split ratios. If either creates a row above C, parity fails. Cancel during preview and verify the original tree and focus survive.
