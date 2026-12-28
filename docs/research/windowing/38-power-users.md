# Two terminals can be a pair or a spare view

## First-person accounts

A [Python programmer (February 2024)](https://news.ycombinator.com/item?id=39327092) normally opens two terminals under a tiling manager, edits a temporary Python file in one and runs it in the other. A [two-monitor tmux user (May 2015)](https://news.ycombinator.com/item?id=9508592) keeps terminals on separate displays connected to the same session. When the main screen is occupied, they call up the same tmux window on the other screen for a quick look.

Display changes can alter the preferred arrangement. One [March 2025 account](https://news.ycombinator.com/item?id=43346953) describes moving from one full-screen window per monitor to usually two side by side on a single 4K screen, sometimes with windows stacked. This person had never tried a tiling manager.

“Swap” also has two meanings:

- A [KDE grid user (June 2019)](https://news.ycombinator.com/item?id=20160366) uses directional shortcuts to exchange positions and separate floating controls for exceptions such as a calculator that stays on top.
- A [user of both modes (March 2025)](https://news.ycombinator.com/item?id=43354209) usually finds it easier to position tabbed containers once and switch the visible application within one container. The other side can stay put.

## Configuration evidence

[Public AeroSpace dotfiles, revision c6fb1b4](https://github.com/omerxx/dotfiles/blob/c6fb1b40b15140f597f374f3ad92ae632f590e35/aerospace/aerospace.toml#L50-L64) automatically float Telegram, Finder, Safari and Mail while retaining a [manual floating/tiling toggle](https://github.com/omerxx/dotfiles/blob/c6fb1b40b15140f597f374f3ad92ae632f590e35/aerospace/aerospace.toml#L167). These rules document configured exceptions; they cannot establish usage frequency. The comments are self-selected anecdotes, with no comparative timing or newcomer testing.

## Platelet implication and proposed test

**Inference:** App identity alone cannot tell Platelet whether a second terminal belongs beside the first. A directional exchange also leaves a separate task unsolved: replacing just one visible partner.

**Test:** Start with an editor and runner tiled 60:40. Open a calculator, dismiss it, then alternate the right side between runner and documentation three times. Ask for a left/right exchange only at the end. Record unintended splits, divider changes and corrective drags. If participants must repeatedly rebuild the pair or move the editor before the final exchange, the proposed join, detach and swap controls fail this workflow.
