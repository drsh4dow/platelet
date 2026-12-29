# History buttons

[Decision #166, E1–E3 and G164](https://github.com/drsh4dow/platelet/issues/166)
· [First shared control #175](https://github.com/drsh4dow/platelet/issues/175)

Use [widgets.controls.Arrow](navigation.blood) for Back and Forward. Give each
host its own Local provider with a Pending slot. Pass the history generation and
logical origin when creating each button. The host routes Focus to the keyboard
owner, sends pointer positions before button events and calls Navigation.take
in the same turn. A true input result means the slot accepted a command. The
host owns the resulting history change. No worker, clock or wakeup is involved.

On a history change, reset with a strictly newer generation and replace the
buttons. A reset drops pending input. A late reset, an old button or a second
request while full cannot displace a command. Keep the slot local to the event
thread. The [executable contract](navigation_tests.blood) runs identical events
against Local and a test-only receiver. It checks what the host takes, including
after cancellation, exhaustion and reuse.

## First reference

Before #175 there was no native reference for this control. The
[Places design](https://github.com/drsh4dow/platelet/issues/124#issuecomment-8147595379)
and [geometry B](https://github.com/drsh4dow/platelet/issues/165#issuecomment-8164064501)
are the reason for this baseline. After: Back at rest, hovered, held and
keyboard focused, then disabled Forward. Each group shows 100%, 150% and 200%,
first at 420 logical units and then at 950. The preview pads rows on the right.

![Mocha history buttons at both widths and three scales](navigation.png)

Run `blood test src/shell/widgets/controls` from the workspace root. The
[gallery](gallery_tests.blood) renders with the repository's CPU Canvas and
the workspace toolchain. The font set is empty: both chevrons are vector
strokes, with no text shaping, icon theme or system fallback. BLAKE3 covers
every RGBA byte in row order before preview padding. Allowed variation: zero.
Checks never rewrite the references.

For a deliberate change, retain the old preview and digests in Git. Record the
reason, affected rows and before/after revisions here. To inspect a candidate
in a disposable checkout, insert these lines before the hash in fingerprint:

```blood
let png = image.png_encode(image.Image { w, h, pixels: pixels.clone() }) ?? []
let _ = dbg(std.enc.base64_str(png, .Standard))
```

Use `blood test src/shell/widgets/controls/gallery_tests.blood --show-output`
and decode the PNG line for each row. Inspect both versions. Replace only the
reviewed digests and preview, remove the diagnostics, and rerun both test files.
A reference update cannot waive the separate target, keyboard, description
and outline assertions.

## Evidence and limits

- Development and release: five control tests passed. A one-device-pixel input origin
  error left the focused raster unchanged and failed the recipient sweep.
  The sweep checks every pixel center at 100%, 150% and 200%, plus one
  pixel outside each edge. Excluding [31.5, 32) from the hit area alone
  failed the sweep at 200%; restoring the control passed all five tests.
  Suppressing focus lost the outline. Clearing physical column 90 at 150%
  changed the digest with both neighbors intact. A stale reset initially
  re-enabled generation 7 after 8; both providers now reject it.
- The 36 × 36 target includes whitespace and excludes the next six units.
  Focus adds an inset outline without moving the chevron. Solid Mocha color
  contrast against Base is 11.34:1 for the active icon, 10.74:1 for the ring
  and 3.36:1 for the disabled icon. State transitions are immediate.
- This is native offscreen rendering and scripted input. No Files window,
  physical pointing, AT-SPI client, screen reader or hardware was exercised.
  Text and fallback fonts, host layouts and the wider gallery belong to
  [#248](https://github.com/drsh4dow/platelet/issues/248).
