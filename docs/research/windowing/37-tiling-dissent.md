# A quick terminal needn’t take a third of the screen

## First-person evidence

In December 2020, a user who had [gradually left dynamic tilers](https://news.ycombinator.com/item?id=25440923) challenged the assumption that every open window needs simultaneous display. Their preferred static tilers stacked windows until they explicitly split the screen. [Their concrete example](https://news.ycombinator.com/item?id=25465745): opening a terminal for a quick task preserved the splits automatically. On dynamic tilers they had needed a special floating-terminal shortcut to prevent rearrangement. They also switched windows by searching titles, making it practical to leave some windows hidden.

That preference can persist. [A Notion user](https://news.ycombinator.com/item?id=25442680) reported several years of manual tiling and tabbing after disliking automatic tiling. [An Emacs window manager user](https://news.ycombinator.com/item?id=25443651) specified a stricter requirement: every launch should occupy the focused tile. They disliked overlap and wanted to bring an existing window into that tile directly, too.

**Counterexamples.** [A user leaving Sway after moving to a 48-inch OLED](https://news.ycombinator.com/item?id=25454044) wanted a centered working window and found repeated manual placement decisions burdensome. They preferred automatic layouts. [Another user running i3-gaps for a couple of years](https://news.ycombinator.com/item?id=25440623) welcomed dedicated shortcuts for differently positioned floating terminals.

**Limits.** These are self-selected replies in [one i3 discussion](https://news.ycombinator.com/item?id=25440540), likely overrepresenting people comfortable configuring shortcuts. The person leaving dynamic tilers gave no duration. These reports establish competing preferences; they cannot estimate churn or predict newcomer success.

## Platelet inference and test

Floating launches preserve split geometry but may obscure the reference a user wanted to keep visible. Explicitly joining every new window may impose the repeated decisions the Sway user disliked.

Compare floating, automatic splitting and temporary replacement inside the focused tile in randomized order. Start with editor and reference at 60:40. Ask participants to consult the reference while running a quick terminal command, then repeat with a terminal needed alongside both apps. Record reference occlusion, placement actions and recovery of the original split. If floating requires no more corrections and keeps the reference equally readable across both tasks, the case for a separate replacement action weakens.
