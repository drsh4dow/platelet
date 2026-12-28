# Finding a familiar window after its neighbours move

**Window finding.** In [Tak et al., INTERACT 2011, §§6–7](https://dl.ifip.org/db/conf/interact/interact2011-1/TakSGC11.pdf), 12 participants made 80 cued switches per condition among 15 windows from eight applications. Mean switching time with SCOTZ, a full-screen overview grouped by application, was 1.2 seconds versus 2.1 for both Alt+Tab and taskbar thumbnails. Direct taskbar buttons averaged 1.1 seconds, statistically indistinguishable from SCOTZ, but were unavailable for applications with multiple windows.

The crucial detail: [the experiment froze the treemap](https://dl.ifip.org/db/conf/interact/interact2011-1/TakSGC11.pdf) (§6.4). Researchers preset application zones to reflect target frequencies. Grouping, target size and invocation method also differed across tools. The result cannot isolate spatial memory or show how quickly people relearn locations after a split.

**Reordering.** In [Findlater’s 2004 controlled menu study](https://www.cs.ubc.ca/labs/imager/th/2004/Findlater2004/Findlater2004.pdf) (chapters 3–4; 31 completed, 27 analysed), both menus began with the task’s four most frequent commands above a divider. Keeping them there beat moving commands across the divider by frequency and recency in all three presentation orders. The static design had advance knowledge of demand.

[Findlater and McGrenere, CHI 2008](https://www.cs.ubc.ca/~joanna/papers/CHI2008_Findlater.pdf) tested a different mechanism: duplicate three predicted commands above an unchanged menu (36 participants, 34 analysed). At 78% accuracy, adaptation sped selection versus static menus on small screens only. Across screens, infrequent selections were faster with static menus than with either adaptive menu.

**Inference for Platelet.** These tasks give little reason to reorder windows on focus. They leave automatic insertion open: shrinking one sibling can preserve neighbourhoods, while a new floating window can obscure a familiar target completely.

**Proposed test.** Counterbalance floating launch and automatic local splitting after users learn two side-by-side windows. Cue returns to each original immediately after launch and after closing the newcomer. Record first-click errors and time to correct focus separately for each side and for covered versus visible targets. If splitting improves returns to the displaced window without slowing returns to its neighbour, spatial familiarity alone is a weak argument for floating every launch.
