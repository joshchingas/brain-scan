# How the Map tab is drawn

Josh taught these rules by hand on 2026-12-08. They replace every earlier Map rule (rows above and
below CLAUDE.md, lanes, routes around the outside, hops). That evening, on the website-builder map, he
brought back one route around the outside as his own last resort: under the whole Map. **They apply to the Map tab only.** The
Access tab, the Data map and every skill or agent page stay exactly as they are, in look and in how
they work.

These rules are for both maps: brain-scan's Map, and the Map tab of this project's own brain diagram
(`the-brain-diagram` skill). Josh chose one drawing code for both, so they can't drift apart.

- `map-examples/arrows.drawio` is the **answer key**, with every pill and arrow named. Each arrow's
  id starts with its type letter (A to G below). The Map must draw every arrow like the matching one
  in the key. Page "Arrow key" is Josh's own drawing. Page "G: way up blocked" is arrow G as the code
  drew it on another project's map, which Josh approved ("Looked really good", 2026-12-08), and page "G: going
  down" is the brain map case (client-data-map → `build_client_map.py`). Josh approved a G there
  ("Wonderfully done", 2026-12-08), then on 2026-12-10 chose the one-turn L (arrow F) for it instead,
  so the page now holds an F. Both pages are kept so any change to F or G shows up in the test.
- `map-examples/*.png` are Josh's screenshots from the lessons (kept in his copy only, not the client
  download). `08` shows a WRONG arrow on purpose
  (tool → skill); `09` shows the right one. `12` and `13` come from the website-builder scan
  (2026-12-08). Each pair is WRONG then RIGHT (Josh's fix); the rules they teach are waiting for his OK.
  - `12` → `13`: a skill → workflow arrow cut across the middle of its own workflow pill. Josh's fix
    leaves the skill's bottom center, drops 40px, runs under both pills and comes up into the
    workflow's bottom at (0.75, 1). 0.75 isn't fixed: it was the cleanest free spot (0.5 was taken by
    the workflow's arrow C). Josh drew the U only because another arrow ran just under the straight
    path. Once that arrow moved, he made this one straight like `17`. So the U is the second choice,
    for when a straight line isn't clean.
  - `14` → `15`: a skill → tool arrow (G) cut across the whole middle of the Map, through two
    workflows. Josh's fix leaves the skill's bottom center, drops below the lowest pill on the Map,
    runs across under everything, then comes up G's usual lane and enters the tool's right end as
    before. Josh: run 40px below the lowest pill in the whole diagram, and going under everything is
    the fallback for any arrow that can't get across cleanly.
  - `16` → `17`: the mirror of `12`, a skill → workflow arrow that went across at mid height and into
    the workflow's bottom center, through the pill. Josh's fix is one straight line from the skill's
    side (1, 0.5) into the workflow's facing side (0, 0.5), since nothing is in between.
  - `18` → `19`: arrow G from analyze-assets to `asset-report.json`, whose lane is to the skill's
    right. G always left the left side (both approved G cases had the item to the left), so it ran
    back across its own pill and through frontend-design. Josh's fix: G leaves the side facing its
    lane, and frontend-design moves out of the arrow's way (down 75px, to 25px below analyze-assets,
    and left 70px). Josh's answers: G always leaves at 0.8 of its height, on whichever side faces its
    lane (he drew 0.75, a draw.io snap point; "it doesn't matter all that much"). A pill pushed aside
    can go to any spot at least 25px clear of everything else; the 70px left wasn't a rule.
  - `20` → `21`: a second workflow running a skill already drawn under the first workflow
    (enhance workflow → frontend-design). `20` is the leftover after frontend-design moved: a
    slanted line into its top. Josh's fix leaves the workflow's side facing the skill, runs a short
    way out to a lane just past the skill's near end, goes down to the skill's middle and enters its
    facing side (1, 0.5): arrow D's shape, from a workflow. Open: that lane runs 7px beside arrow D
    from CLAUDE.md to website-optimizer.
  - `22` → `23`: arrow D from CLAUDE.md to frontend-design, a skill sitting right under CLAUDE.md.
    D's lane landed inside CLAUDE.md's width (the code only checked for a lane along its edge), so
    the line ran through CLAUDE.md and `asset-report.json`. Josh's fix, "as straight as possible": out
    CLAUDE.md's bottom-right corner (1, 1), straight down, one turn into frontend-design's right side
    (1, 0.5). He redrew D-37 to match. Both D arrows now share one line down from that corner, which
    splits in a T: left into frontend-design's right side, right into website-optimizer's left side,
    both on the same row.
  - `24` → `25`: a workflow running a second skill (build workflow → frontend-design). `24` is the
    slanted leftover after frontend-design moved. Josh's fix ("not too complicated, just a bit more
    appealing to the eye") is the shape the code first drew: down the trunk it shares with the first
    skill's arrow C, across 20px above the first skill's top, then down into the second skill's top
    center (0.5, 0). This settles "a parent that runs more than one skill".
  - `26` → `27`: the second workflow running a skill drawn under the first (enhance workflow →
    analyze-assets). The X arrow ran across and down through the build workflow's pill. Josh's
    fix: out the enhance workflow's bottom at (0.25, 1), the cleanest free spot (0.5 is its arrow C),
    down to the skill's mid height, straight into its facing side (1, 0.5). With `21`, this settles
    "a skill run by two workflows": the second workflow comes into the skill's side, with as few
    turns as stay clean.
  - **Josh's finished map:** `data/brain-scan-lessons/website-builder/brain-scan_josh-edit_v9.drawio`
    (2026-12-08), clean on every page. `asset-report.json` now hangs off analyze-assets' trunk
    (the writer). Both workflows read it, so each comes into its right end at the same point, from
    two lanes side by side. C-33 drops into frontend-design's top at (0.75, 0), the cleanest free
    spot, because the center would cut through the file. The run under the Map sits exactly 40px
    below the lowest pill.
  - Two arrows from different pills may end at the same point and share the last stretch into it
    (Josh, 2026-12-08: X-53 and D-36 into frontend-design, G-47 and G-48 into `asset-report.json`;
    up to 600px since 2026-12-10).
- **The Zylos lessons** (2026-12-10, `data/brain-scan-lessons/zylos/`: Josh's file and a
  before/after screenshot pair per arrow; `map-examples/zylos/` holds his Map as `key.drawio` and the
  scan). Zylos has 13 skills, five of which run comm-bridge's scripts; its Map failed with 12 problems.
  Josh redrew six arrows:
  - `01` restart-claude → `c4-send.js` ran across the whole first row and through three pills to reach
    the script's right end. Josh: out of restart-claude's bottom center, down to the script's middle,
    straight into its **left** end, the end facing the caller. Josh: "the left side and the right side
    of tools and assets ... are where I want the connection points to happen", and yes to "whichever
    end faces the caller".
  - `02` scheduler → `c4-db.js`: the same L, from the bottom center into the left end.
  - `03` new-session → `c4-control.js` kept G's shape, but G's start at 0.8 of the side ran straight
    through upgrade-claude. Josh moved the start to new-session's top-left corner (0, 0), so the first
    stretch passes above it. The lane went further out too: 20px past `c4-control.js` was only 4px
    from the wider `c4-dispatcher.js`.
  - `04` upgrade-claude → `c4-send.js`: out of upgrade-claude's top at 0.25 (the center takes
    activity-monitor's arrow C), straight up, left into the right end. "How much more spaced that is."
  - `05` dashboard → `c4-send.js`: out of dashboard's top at 0.25 (the center takes comm-bridge's C;
    0.75 would run on top of comm-bridge's tools trunk), up, right into the left end. It starts under
    dashboard's "starts itself" tag: "Arrows can be anchored to any part of the skill, even if a tag
    covers it, but the arrow just needs to go behind the tag." It rides restart-claude's line in for
    the last 100px: "Sharing the last 300px is fine if it is necessary", then "make this 600".
  - `06` activity-monitor → new-session (arrow C, its second skill) ran along the top of
    activity-monitor's own scripts. Josh: out of activity-monitor's right side at mid height, across to
    the line CLAUDE.md already draws into new-session's right side, and down it ("follow it all the
    way down"), sharing about 210px.
  - The order these teach (Josh, 2026-12-08), first clean one wins: (1) straight across, side to
    side; (2) a short U 40px under the two pills; (3) under the whole Map, 40px below its lowest pill.
    Josh: "Where you can do a straight line connection do it", but a straight line never overrides
    the rules in this file. If it would break one (an arrow type drawn differently from the key, a
    pill too close, a line through a pill), draw what the rules require instead.
- **The plugin-pills lesson** (2026-12-11, `data/brain-scan-lessons/plugin-pills/`: Josh's file
  and screenshots). On test map B he copied CowAgent's 'chat plugins (10)' group pill ten times into
  two columns above the connected apps, each fed by a trunk from the top box, hung a script under one
  of them, and copied a connected app further out on its row. Josh: "Each plugin name then will go
  into each pill, and its scripts can live in the reference page", scripts orange and assets purple,
  the plugins in their listed order, "off by default" said on the page rather than in a tag. His file
  is a sketch: lines a few px off or loose are to be ignored; the look is the spec (Levels and
  placement, 2, and arrow P).
- **A good example to refer to** (2026-12-14, `data/brain-scan-lessons/claude-setup/`: his screenshot,
  the map and its scan). julirsch/Claude-setup drawn as if every optional add-on were installed: five
  connected apps along the top with plugin and red tags, an agent with two tools, an index skill
  (toolkit) with five guides under it, two more index skills, and 'not yours' corners. Josh: "It is
  great! Save it as a good example of a map to refer to." Nothing new was taught; it shows the rules
  working together on a mid-sized setup. `map-examples/claude-setup/` keeps it from changing.

## What goes on the Map

Only these: the entry file (CLAUDE.md or AGENTS.md), connected apps, an app's own plugins, agents,
workflows, skills, tools and assets.

Data files, references, folders and outside services are left off. They are still on each skill's own
page, the Access tab and the Data map.

## Levels and placement

CLAUDE.md → agents (yellow) → workflows (red) → skills (teal) → tools (orange) and assets (purple).
Connected apps (blue) sit above CLAUDE.md.

1. **First row** (straight off CLAUDE.md, arrow A), on both sides of it. Going outward from CLAUDE.md:
   agents first, then workflows, then skills that no agent or workflow runs. With no agents, skills
   are the first row (`01`, and Josh's screenshot of a skill beside an agent).
2. **Connected apps**: one blue pill per app, side by side above CLAUDE.md, each with its own arrow B
   (`02`). More apps keep building out sideways on the same row, alternating left and right (Josh,
   2026-12-11, his capture6: a third app further out on the left). Neighbors keep 40px between their
   pills, more when their corner tags would come within 8px of each other.
   **An app's own plugins** (Josh, 2026-12-11, CowAgent's chat plugins, `plugin-pills` lesson): one
   brown pill per plugin, in two columns above the connected apps, in the order the scan lists them:
   the first half on the left, top to bottom, then the rest on the right (with an odd count the left
   gets the extra one). A trunk rises from CLAUDE.md's top at each quarter (0.25 for the left column,
   0.75 for the right), past the connected apps, and branches into each plugin's side facing it (arrow
   P). Each plugin works like a skill: its own page, its own red and gray tags, and its tools (orange)
   and assets (purple) hanging off its bottom-right point by arrow E. The lowest plugins sit 60px above
   the connected apps' tags (or CLAUDE.md's top when there are none); rows keep 50px between one
   plugin's tools and tags and the next one's tags. A plugin that manages the others (godcmd turns them
   on and off) gets no arrows for it: its page says so. Arrows between plugins that run each other's
   scripts aren't drawn yet: when a real project has one, Josh draws how it should look.
3. **Under an agent or workflow**: the skills it runs, each straight below it (arrow C, `03`). A
   workflow is drawn like an agent: it always hangs straight off CLAUDE.md, never under an agent;
   the skills it runs sit under it, and its own tools and assets go on its trunk.
   **A skill that calls another skill** in its own instruction file is a parent skill. The skill it
   calls (the child) sits straight below it with arrow C, the same as a skill under an agent (`10`).
   A child is assumed to run only when its parent runs.
4. **A skill the user can also start with a prompt** gets an extra arrow from CLAUDE.md (arrow D,
   `04`, `11`). This applies to a skill under an agent, a workflow or a parent skill. Draw it only if
   the skill and instruction files show the skill can be started directly; if it only ever runs from
   its agent, workflow or parent, it gets no arrow from CLAUDE.md.
5. **Tools and assets** always hang off the bottom-right point of whatever runs or makes them (arrow
   E, `05`, `06`). They are the lowest level: nothing hangs off them. A tool or asset that two things
   use is drawn once: **a file hangs under the pill that writes it; anything else (a script two
   skills run, a file nobody here writes) hangs under the first one drawn** (Josh, 2026-12-08, so a
   pill's trunk shows what it owns). The others get arrow F (or G when F's way up is blocked).
6. **Spacing** (`07`): never squeeze a pill into the space beside another pill's tools and assets.
   Move it down below them and make its arrow longer. A long straight arrow is fine; a jumbled one
   isn't. A parent's second skill sits beside the first one's pill and moves down below the first
   one's tools and assets when they're in the way (Josh's v9: frontend-design under
   `asset-report.json`).
7. **The pill moves, not the arrow** (Josh, 2026-12-08, `18` → `19`): when an arrow has no clean
   route, the pill it points to (never a first-row pill) moves to the nearest spot, sideways or down,
   that keeps it 25px clear of everything else and gives the arrow a clean route. Its tools, assets
   and anything under it move with it. Any spot 25px clear is fine.

## The arrow types

Every arrow goes from the caller to what it uses: CLAUDE.md → agent → skill → tool. Never from a tool
to a skill: a tool doesn't decide to use a skill; a skill runs the tool.

| Type | From → to | How it's drawn |
|---|---|---|
| A | CLAUDE.md → first-row pill (agent, workflow, or skill) | Leaves the middle of CLAUDE.md's side facing the pill, runs straight out, turns down into the pill's top center. Several A arrows may share that point. |
| B | CLAUDE.md → connected app | Leaves CLAUDE.md's left side a quarter of the way down (above the A arrows), runs out, turns up into the app's bottom center. |
| C | Agent, workflow or parent skill → the skill it runs | Straight down from the bottom center to the skill's top center. A second skill (`24` → `25`): down the same trunk, across 20px above the first skill's top, down into the second skill's top center, or its least crowded free quarter if the center isn't clean. **When none of that is clean** (Zylos `06`): out of the parent's side facing the skill at mid height, straight across to a lane 20px beside the skill (its near side first, then a lane another arrow into its side already uses, then its far side), down, and into the skill's side facing the lane. |
| D | CLAUDE.md → a skill under an agent, workflow or parent that the user can also start | Leaves the same point as A, runs out to a lane beside the skill's column, down, and into the middle of the skill's side facing the lane (`D-skill-left`: lane 50px outside the column; `D-skill-child`: lane 20px inside it). If the lane would run along CLAUDE.md's own edge, it leaves CLAUDE.md's bottom corner on that side instead. If a tool or asset blocks the lane before the skill's side, the arrow steps across above it and drops into the skill's top at its inner quarter (0.25, 0) (`D-skill-right`). **When none of that is clean** (`22` → `23`, "as straight as possible"): a lane beside either side of the skill, straight down from CLAUDE.md's bottom when the lane is under it (its corner when the lane is at its edge), or the lane another D arrow already uses (one trunk, a T), then one turn into the skill's side facing the lane. Fewest turns wins. |
| E | Agent, workflow or skill → its tools and assets | One trunk drops from three quarters of the way along the pill's bottom edge (exit 0.75, 1). From the trunk, a short arrow goes right into the left end (0, 0.5) of each item. **Square corners** (`rounded=0`). Items start 20px right of the trunk; the first sits 20px below the pill; one every 30px (20px tall, 10px apart). Tools first, then assets. |
| F | Skill → a tool or asset already drawn under something else | **The L, one turn** (Zylos `01`, `02`, `04`, `05`): out of the skill's top or bottom, whichever faces the item's row, straight up or down to the item's middle, then straight into the item's end that faces the skill: its left end (0, 0.5) when the skill sits to the left, its right end (1, 0.5) otherwise. The center spot first; when an arrow already uses it or it isn't clean, the quarter nearer the item, then the other one. In the answer key the top's center and 0.25 are taken, so it leaves at 0.75. |
| G | The same as F, when no L is clean: its way is blocked (by the pill's own parent and its tools, for example), or the item sits level with the pill | Leaves the skill's side facing its lane at 0.8 of its height (below where D comes in): the left side when the lane is to the left, the right side when it's to the right (`18` → `19`). Runs to a lane past the item's end facing the skill (20px past a right end; 40px past a left end, since the item's own trunk runs 20px out there), up or down to the item's row, then into that end. When another pill's arrow already uses that lane, the lane moves 20px further out (both workflows reading `asset-report.json`). When the stretch out of the side at 0.8 isn't clean, it leaves that side's corner instead, the top corner when the item is above (Zylos `03`). If nothing is clean, it goes under the whole Map (`14` → `15`). Josh approved it going up on another project's map. |
| H | A skill (or anything) → a first-row pill it starts, such as a skill that starts its workflow | Straight across, side to side at mid height (`16` → `17`). If that isn't clean, a short U: out of its bottom, down 40px below both pills, across, up into the target's bottom at its least crowded free spot (`12` → `13`). Then under the whole Map. |
| I | A second caller → a skill drawn under something else, such as a second workflow running a skill drawn under the first | Into the skill's side facing the caller (`20` → `21`, `26` → `27`): out of the caller's bottom free spot, down to the skill's mid height and straight in (one turn); or out of the caller's side, to a lane just past the skill's near end, down, and in. Fewest turns wins. Then under the whole Map. |
| P | CLAUDE.md → one of the app's own plugins (Josh, 2026-12-11) | Leaves CLAUDE.md's top at the quarter on the plugin's side (0.25 left, 0.75 right), straight up the trunk past the connected apps, one turn into the middle of the plugin's side facing the trunk: the right side (1, 0.5) for the left column, the left side (0, 0.5) for the right. Every plugin on a side shares that trunk exactly. The plugins' near edges sit 160px out from the trunk, further when a plugin's tags or a left plugin's tools and assets need the room (20px clear), the same distance on both sides. |

**Under the whole Map** (`14` → `15`, Josh: the fallback for any arrow that can't get across cleanly):
out of the pill's bottom (center first), down to 40px below the lowest pill on the Map, across, then up:
into an item's right end by its lane, or into a pill's bottom.

**Choosing a route:** the answer key's shape first. When it isn't clean, the clean route with the
fewest turns; on a tie, center spots before quarters and 20px lanes before closer ones. If nothing is
clean, the pill it points to moves (Levels and placement, 7). Only if that fails too is the arrow drawn
the nearest way and listed for Josh (type X), and the overlap check fails.

**F and G, in order** (Josh, 2026-12-10), the first clean one wins:
1. With 20px of room from every pill, into the end facing the skill: the L (F), then G from 0.8, then
   G from the corner. Then the same three into the other end (Josh's v9: the build workflow sits right
   over analyze-assets, so it comes into `asset-report.json`'s right end).
2. Under the whole Map (`14` → `15`: Josh chose this over an L squeezed 10px past two pills).
3. The same as 1 with only 7px of room ("a necessary evil, and it's okay"). Zylos `03` lands here:
   new-session's corner start passes 15px above upgrade-claude.

A skill's top edge has three spots: 0.25 takes D in, 0.5 takes C in, 0.75 sends F out. Any edge's
spots can take an H or I arrow when free: center first, then the quarter nearer the other end.

**Styles** (copy from the key, don't retype):
- Arrows A, B, C, D, F and G: `edgeStyle=none;html=1;` with exit and entry points and explicit bends.
  Black, rounded corners (draw.io's default).
- Arrow E: `endArrow=classic;html=1;rounded=0;exitX=0.75;exitY=1;entryX=0;entryY=0.5;` with one bend
  at the trunk.
- Crossings where a D, F or G arrow has to pass a line are fine; arrows never run through a pill.
- **Lines side by side** (Josh, 2026-12-08): two lines from different pills may run 7px apart; that's
  "a necessary evil, and it's okay". Under 7px is a problem, since you can't tell which line is
  which. Lines from the same pill may share one line exactly; otherwise they keep 7px too (a line
  1 to 6px from its twin reads as a blurred double line; Josh: "yes"). Two arrows that end at the
  same spot on the same pill, tool or asset may share their last stretch into it, up to 600px back
  from that spot, over as many legs as it takes (Josh, 2026-12-10; it was 40px "for now"). So one
  arrow can join another's line and ride it in (Zylos `05` and `06`). Arrows into different spots
  share nothing.
- **Arrows under tags** (Josh, 2026-12-10, Zylos `05`): an arrow may start or end at a spot one of its
  own pill's tags covers, and it runs behind the tag. Tags are drawn after every arrow, so they always
  sit on top. Running under any other tag is still a problem.

## Sizes and gaps

- CLAUDE.md 180×80. Agent, workflow, skill and app pills 160×50 (`fontStyle=5`: they link to their
  pages). Tools and assets 20px tall, as wide as their name, font 10.
- First row: 50px below CLAUDE.md. The pills next to CLAUDE.md sit 20px out from its sides. Further
  pills sit past the tools and assets of the pill before them, and past its tags: a tag wider than half
  its pill slides past the arrow at the center and can stick out up to 42px, so the code measures how
  far each pill's tags stick out and keeps 40px between neighboring columns' tags.
- Connected apps: 70px above CLAUDE.md.
- A skill under an agent, workflow or parent skill: 40px below it.
- **Clearance** (Josh, 2026-12-08): if a box or arrow intrudes on that spot, move the pill in any
  direction until it is at least 25px from everything else, boxes and arrows alike, and lengthen its
  arrow. The fixed spacing inside the scheme stays as drawn: the 20px offsets, the tool and asset
  lists, and a pill's own arrows. The layout check fails on anything closer than 25px.

## Colors on the Map

Agents `#FFF176`/`#F9A825`, workflows `#FF6666`/`#CC0000`, skills `#67C6C0`/`#4A9E9E`, connected apps
`#66B2FF`/`#0066CC` (the Map only; other tabs keep their blue), an app's own plugins `#BCAAA4`/`#6D4C41`
(brown, so they can't pass for a skill, an app or an asset), tools `#FF7043`/`#E64A19` with white
text, assets `#CE93D8`/`#7B1FA2`, CLAUDE.md `#F5E6C8`/`#8B7355`. Gray and red tags stay on pill
corners as before, and the Key and Vitals Check stay under the Map.

## Keeping arrows right

- `scripts/draw_map.py` draws every Map arrow through one function per type (`arrow_a` to `arrow_e`,
  `arrow_f` for F and G, `arrow_d_any` for D when the key's shape isn't clean, `arrow_call` for H and I,
  `arrow_p` for P), choosing among
  routes with `best_route` and checking each with `is_clean`, the same rules as the overlap check.
  Nothing else draws Map arrows. Each arrow's id carries its type (`map-E-12`). The pill-moving step
  is at the end of `layout_map`.
- The layout check fails on: an arrow that isn't one of the types; an arrow from a tool or asset; a
  tool or asset arrow off the bottom-right point; a line that doesn't start and end where its style
  says (draw.io would draw that leg slanted); pills closer than 25px.
- **The overlap check** (`scripts/check_drawio.py`, run by `draw_map.py` on the saved file and by the
  test on every answer-key page) fails on: a line through a pill, including cutting across the two
  pills it joins; a line closer than 7px to a pill it doesn't join; two lines from different pills
  closer than 7px (but for a shared ending up to 600px); a line under a tag, unless it's a tag of the
  pill it starts or ends at and the line starts or ends under it; boxes on top of each other. It holds for every arrow, including new ones not in
  the key yet: a map with an overlap is never done (Josh, 2026-12-08). The code still aims for 20px
  between an arrow and a box.
- `python scripts/test_map_arrows.py` redraws each page of the answer key from a made-up scan and
  compares every arrow's type, exit and entry points, corners and bend directions with
  `map-examples/arrows.drawio`, plus the spacing on Josh's page. It also redraws each of Josh's lesson
  maps (`map-examples/website-builder/`: his finished v9 as `key.drawio`, and `scan.json`;
  `map-examples/zylos/`: his six Zylos fixes; `map-examples/plugin-pills/`: the plugin columns he
  approved on 2026-12-11; `map-examples/claude-setup/`: the Map he approved on 2026-12-14 as a good
  example to refer to) and checks
  every arrow leaves, enters and bends the way he drew it; the exceptions, each with its reason, are
  in `LESSON_MAPS` in the test. **Run it after every change to the Map code.** Lesson folders and the
  screenshots stay out of the client download; the test skips a lesson that isn't there.
- **A new situation:** if a project needs an arrow no route covers cleanly, even after its pill moves,
  the script draws it the nearest way, prints it under "New arrows, not in the answer key yet" (type
  `X`, or another type marked new), and the overlap check fails. Show Josh. Once he draws how it
  should look (screenshots before and after, the saved file backed up), add it: to this file, the
  route functions, a lesson folder or answer-key page, and the test (that's how G, H and I were added).
- Pill widths are multiples of 4 and item widths are even, so every arrow point lands on a whole pixel.
- **Tags:** a corner where a tag would have to slide into an arrow running down past the pill is
  skipped, and the tag takes the next free corner in the usual order (Josh approved it on another project's map:
  a review skill's "reads outside content" sits at its bottom right).
- **Which tags get the corners** (Josh, 2026-12-10, `data/brain-scan-lessons/plugin-tag/`): the
  red tags first, one per red word, the first at the top right as always; then the gray tags; then
  the gray plugin tag ("inbrowse plugin"). Four corners at most: the rest go on the pill's own page,
  along the top edge of the pill at its top, ending at its top right. Corners fill top right, top
  left, bottom left, bottom right. A bottom-right tag stays 8px clear of a bottom-left one, and a red
  tag in a bottom corner reaches no lower than a gray one (so it clears the first tool's tags).

Workflows stay red even though red tags mean "most risky" (Josh, 2026-12-08): the light red pill and
the small dark-red tags read differently.