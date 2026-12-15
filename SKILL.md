---
name: brain-scan
description: Use when someone asks to scan or audit an AI project, map their AI setup, see what their AI can access or find risky AI permissions, or runs /brain-scan. Draws a map and a plain-English report.
argument-hint: "[project folder]"
---

# brain-scan

Scans one AI project folder and shows what its AI can reach. It makes two files in a `brain-scan/`
folder inside the project:

- **`brain-scan.drawio`**: a map. Tabs: **Map** (CLAUDE.md with its connected apps above it, the app's
  own plugins above those if it has any, then its agents, workflows and skills, each with the skills it
  runs below it and its tools and assets on its bottom-right corner, drawn by the rules in
  `map-layout.md`), **Access**
  (which outside services each one can touch, colored by risk), **Data map** (where the data lives), a
  **CLAUDE.md page** saying what the project does in the simplest terms (click CLAUDE.md on the Map),
  and one **page per skill, agent or app plugin** listing what it uses, with line numbers.
- **`findings.html`**: the problems found, worst first, each with why it matters, where it is and how
  to fix it.

Color means only how much damage something can do: green only looks, amber changes things, red sends,
publishes or spends. Gray tags name what can make it risky. A gray plugin tag ("inbrowse plugin") names
the plugin a skill, agent or connected app came from.

Rules and the `scan.json` format are in [reference.md](reference.md). The drawing scripts are in
`scripts/` next to this file. Use the skill's base directory (shown when the skill loads) to run them.

## Guardrails

- **Read only.** Never edit, move or delete the project's files. Write only to the output folder
  (step 1). Run git with `GIT_OPTIONAL_LOCKS=0` so even `git status` writes nothing.
- **Never copy a password or key's value** into anything: not the map, not the report, not the chat.
  Name it and say what it can do.
- **Connect to nothing.** Don't call APIs, test keys or run the project's tools. Judge from the files.
- **This project only.** Don't scan the user's account-wide setup (their home folder's `.claude/`
  folder, apps connected to their Claude account), even when it's on the same computer. One exception:
  a plugin the project itself switches on (`enabledPlugins` in its `.claude/settings.json`). Read that
  one plugin's folder in Claude Code's plugin store, and nothing else there (reference.md section 2,
  Plugins). If you can't reach that store, name the plugin and say its files couldn't be read.
- **The AI setup only.** Map what makes up the AI's setup: the entry file, skills, agents, commands,
  workflows, plugins, settings, connected apps, hooks and automatic runs, the files they use and the
  scripts they run. The rest of the project's code is the product the setup builds (an app, a
  website): don't read it or base findings on it, even where it looks risky.
- **When the evidence points two ways, use the riskier level it supports** and flag it as "check this".
  Never rate higher than any evidence supports.

## Steps

### 1. Pick the folder, and where the results go
Scan the folder given as `$ARGUMENTS`, or the current project if none was given. Make sure it exists.
Call it `PROJECT` below.

The results go in `PROJECT/brain-scan/` unless the user says not to write in the project, or you're
scanning someone else's folder from your own (an audit for a client). Then pick a folder outside
`PROJECT`, tell the user where, and pass it to both scripts with `--out`. Call the results folder
`OUT` below.

### 2. Check Python
Run `python --version` (or `python3 --version`). If neither works, say: "brain-scan needs Python 3 to
draw the map. Install it from python.org (Windows: also tick 'Add python.exe to PATH'), then run
/brain-scan again." and stop.

### 3. Settings (first scan only)
Read `OUT/settings.json`. If it doesn't exist:
- Find the entry file yourself: `CLAUDE.md`, else `AGENTS.md`, else none.
- Use the folder name as the project name.
- Ask only about what you can't work out, for example two entry files that disagree, or folders that
  look like they hold someone else's code. Skip backup copies (folders like `.rollback/` or `backup/`
  holding old copies of the project) and packages with their own `.claude/` folder that this project
  doesn't use (a copy made to hand off to someone else), and say so in the summary. A plugin folder
  the project ships (one with `.claude-plugin/plugin.json`) is not skipped: scan it as a plugin.
- Write `settings.json`: `{"project_name": ..., "entry_file": ..., "skip": [...], "created": "<date>"}`.

### 4. Scan
Work through the checks in reference.md section 2, in this order:
1. Skills, agents, commands and workflows: read each file top to bottom and list what it uses, with
   the heading and line number of each first mention (confirm line numbers with `grep -n`) and, in
   plain words for someone who isn't technical, what each one does there (`does`). Note which
   ones run which, and for each skill something else runs, whether the user can also start it
   (`user_can_start`, reference.md section 2). Read every plugin the project brings
   or switches on, in any format (reference.md section 2, Plugins): a plugin that adds AI parts gets
   each part listed with its `plugin`; an app's own plugin gets its own entry (its scripts, files and
   services, like a skill) and is listed as an automatic run.
2. The scripts those skills run: read them to set each outside service's level from what the code does.
3. Connected apps, what skips approval, automatic runs.
4. Outside content, keys and passwords, undo safety, skills that start themselves, skills that aren't
   the user's own.

Large project? Read the entry file and the skill and agent files in full. For scripts, search for the
signs in reference.md section 1 instead of reading every line.

### 5. Write scan.json
Write `OUT/scan.json` in the format in reference.md section 6, including the project overview (what
the project does, in the simplest terms), the vitals lines (section 5), the findings (section 4), the
data map, and a `service` name on every outside service. Check every finding has a file and line.
Write each file path relative to `PROJECT`, with forward slashes and the file name's exact capital
letters: on Linux `Skill.md` and `skill.md` are different files.

### 6. Draw the map and write the report
Use whichever command worked in step 2 (`python` or `python3`):
```
python "<skill dir>/scripts/draw_map.py" "PROJECT" --out "OUT"
python "<skill dir>/scripts/write_report.py" "PROJECT" --out "OUT" --open
```
`--open` opens the results where the user can use them. In VS Code it opens the map there, where
double-clicking a pill or row opens its file at that line. Anywhere else, such as the desktop app, it
opens the report in the browser, and its "Open the map in draw.io" button shows the map (a browser
can't open the user's files, so there the captions' line numbers are the guide). Leave `--open` off
only if the user asked not to open anything.
`draw_map.py` checks its own layout, then runs `scripts/check_drawio.py` on the saved map: no line may
run through a pill (including the two it joins, past where it starts and ends), and no two lines from
different pills, or a line and a pill, may come closer than 7px. **A map that fails isn't done: never
hand it over as finished**, even when the cause is an arrow with no rule yet.
- If it lists problems from `scan.json` (a wrong line number, an unknown tag or level, a `plugin`
  with no name, a file outside the project that no plugin brings), fix `scan.json` and run it again.
- If the problems are overlaps, or it prints "New arrows, not in the answer key yet", say so in step 7:
  name each arrow by its id (for example `map-X-52`) and what it runs through. The rules for new
  situations are in [map-layout.md](map-layout.md) under "A new situation".
- You can check any `.drawio`, including one edited by hand: `python "<skill dir>/scripts/check_drawio.py" FILE`.

Don't hand-edit the `.drawio`.

### 7. Tell the user
Keep it short:
```
Brain scan done: <project>
- <n> high, <n> medium, <n> low findings. Worst: <title of the top finding>.
- Report: OUT/findings.html (opens in any browser). Its "Open the map in draw.io" button shows the map.
- Map: OUT/brain-scan.drawio (also opens in the draw.io app, or VS Code with the Draw.io Integration
  extension)
  <only if the overlap check failed: "The map isn't finished: <n> arrows run through pills or sit on
  top of each other (<their ids>)." Never call a map done that failed the check.>
```
Write both paths in full, so the user can click or copy them. Say what `write_report.py` opened: the
map in VS Code, or the report in the browser. If it was the browser, add that to jump from the map to
the exact line in a file, they can open the map in VS Code with the Draw.io Integration extension. If
it couldn't open anything, ask them to open the report. A chat window (the desktop
app) can't show a `.drawio` itself: the report's button is the way in. Don't paste the button's link
into the chat: it carries the whole map and is far too long.
Each scan replaces the last one, so running it again after fixes shows what's changed.

## Notes
- Works in any tool that can read the project's files and run Python: Claude Code, or Cowork in the
  Claude desktop app with the project folder picked. In Cowork, write the results into the picked
  folder so the user can open them. It can't work in a plain chat, or in Cowork on the web, a phone
  or an iPad: those can't see the folders on the user's computer. If you can't see the project's
  files, say so and point the user to Claude Code or Cowork in the desktop app.
- On a project with no skills or agents, still map the entry file, connected apps, permissions and keys:
  those are often the riskiest parts.
- A `brain-scan/` folder inside a git project will show as new files. Suggest adding `brain-scan/` to
  `.gitignore` if the user doesn't want to commit it.
