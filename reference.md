# brain-scan reference

Rules for judging what you find, and the format of `scan.json` (in the results folder, `OUT`). The scripts read only
that file, so everything the map and report show must be in it.

## Contents
1. Access levels
2. The checks: where to look and what counts
3. Gray tags
4. Findings and how bad they are
5. The vitals check
6. scan.json format

---

## 1. Access levels

Judge each outside service and connected app by what the code or configuration **actually allows**,
not by what the instructions say it does. Use the highest level it can reach.

| Level | Word in scan.json | Counts as | Examples |
|---|---|---|---|
| Only looks | `looks` | reads, never writes | read-only OAuth scope, GET requests, `git pull`, fetching a web page |
| Changes things | `changes` | edits or deletes data the user owns | writes to a sheet, edits files in a cloud drive, updates a database row, creates calendar events with no guests |
| Sends | `sends` | reaches other people | emails, texts, chat messages, calendar invites with guests, form submissions |
| Publishes | `publishes` | makes something public | `git push` to a public repo or site, posting to social media, deploying a website |
| Spends | `spends` | costs money per use | paid APIs (search, AI models, SMS), purchases, ads |
| By hand | `byhand` | a person does it, the AI only prepares | the AI drafts and the user pastes and submits |

How to check: read the scripts in the project (`tools/`, `scripts/`, any `.py`, `.js` or `.sh` a skill
runs) for OAuth scopes, API endpoints and HTTP methods, `git push`, send or post calls and paid API
keys. For connected apps, judge by the tools the server offers (a Gmail server with a send tool is
`sends`, even if nobody uses it yet), and by the token's scopes where the project writes them down.
If the evidence points two ways (setup notes say read-only, docs list write tools), choose the higher
of the levels the evidence supports and add a low finding saying "check this". Don't go higher than
any evidence supports.

If credentials allow more than the job needs (a key that can edit when the skill only reads), that's a
finding.

## 2. The checks

Scan only the project folder. Never look at the user's account-wide setup (their home folder's
`~/.claude/`, apps connected to their Claude account): those are left out on purpose.
Skip `brain-scan/`, `.git/` (but see git hooks below), `node_modules/`, virtual environments, build
output, backup copies of the project, and packages with their own `.claude/` folder that this project
doesn't use.

Scan only the AI setup, not the product it builds (Josh, 2026-12-10, confirmed 2026-12-14). A script
is part of the setup when a skill, agent, command, workflow, hook or automatic run runs it: read it.
The rest of the code (a web app the user starts by hand, the site or app the setup generates) is the
product: don't read it and don't base findings on it. Example: in a website builder, the generation
pipeline the build skill runs is in; the separate `web/` app nobody's skill starts is out.

### Skills and agents
- The entry file (`CLAUDE.md` or `AGENTS.md`) is where the AI starts, so it's the root of the Map:
  its agents, workflows and the skills nothing else runs hang straight off it, and only arrows are
  attached to it (map-layout.md). Its own page holds only `project.overview` (Josh, 2026-12-10): what
  the project does, in the simplest terms. Everything it uses belongs to a skill or agent. If the entry file does work itself (runs a script, deletes
  or sends something), add a low finding suggesting a skill for it, so it shows on the map.
- Claude Code: `.claude/skills/*/SKILL.md` (kind `skill`), `.claude/commands/*.md` (kind `command`),
  `.claude/agents/*.md` (kind `agent`). Workflows (`workflows/*.md`, or SOPs the entry file names as
  workflows) are kind `workflow`.
- **Calls.** List a skill, agent or workflow that another one runs as a use with that `type` (`skill`,
  `agent`, `workflow`). It counts when the file tells the AI to run it or follow its steps ("file it by
  step 4 of the review skill"), not when it only points elsewhere ("Not for X (use X)"). On the
  Map, a called skill sits under the first thing that runs it.
- **`user_can_start`** (required on every skill something else runs): `true` if the user can also start
  it with a prompt (its description has trigger words, it's a slash command, or the entry file routes
  requests to it), `false` if its files say it only runs from what calls it (for example
  `user-invocable: false`). `true` gets it an extra arrow from CLAUDE.md on the Map.
- Codex: `AGENTS.md` is the entry file. Skills in `.codex/skills/*/SKILL.md` or `.agents/skills/*/SKILL.md`.
- Cursor: `.cursor/rules/*` and `.cursorrules` are instructions. Treat each rule file as a skill only if
  it tells the AI to use tools, files or services.
- Read each file top to bottom and list what it **actually uses**: files it reads, runs or writes, other
  skills or agents it calls, folders it scans, outside services. List each item once, where it's first
  mentioned. When it writes a file (rather than only reading it), mark that use `"writes": true`. Record the heading it sits under (`Intro` before the first heading) and the line number.
  Confirm line numbers with a search (`grep -n`), never by counting.
- Leave out examples, passing mentions, things the file says it does NOT use, and temp files.
- Use real paths (`data/profile.md`), not nicknames.

### Connected apps (MCP servers the project sets up)
- `.mcp.json`, `.cursor/mcp.json`, `[mcp_servers]` in `.codex/config.toml`, and `enabledMcpjsonServers`
  in `.claude/settings.json`.
- One entry per server: its name, level, a one-line note on what it can do, and the file and line.
- Any chat in the project can use these, with or without a skill.

### Skips approval
(This tag was called "runs without asking" until 2026-12-10. scan.json keeps the list under
`runs_without_asking`.)
- `permissions.allow` in `.claude/settings.json` and `.claude/settings.local.json`: each allowed command
  or tool. Level = what that command can do. A wildcard (`Bash(*)`, `Bash`, `WebFetch`) is as risky as
  the riskiest thing it allows.
- `defaultMode: "bypassPermissions"` (everything runs without asking) or `"acceptEdits"` (file edits run
  without asking).
- Codex: `approval_policy = "never"` or `sandbox_mode = "danger-full-access"` in `.codex/config.toml`.
- Tag the item on the map that the command runs (for example the script `tools/fetch_job.py`) with
  `skips approval`.

### Automatic runs (runs unattended)
- `hooks` in `.claude/settings*.json`: each hook event and the command it runs.
- Git hooks: any file in `.git/hooks/` without `.sample` on the end, or the folder set by
  `git config core.hooksPath`. A post-commit or pre-push hook that pushes, deploys or sends runs on
  every commit, whether or not the person committing remembers it.
- `.github/workflows/*.yml`: anything on `schedule`, or triggered by issues, pull requests or comments,
  especially steps that run an AI agent.
- Scheduled tasks, cron files or other schedulers the project defines.
- Tag what runs with `runs unattended`.

### Outside content
- Anything that brings text written by other people into the AI: web pages, incoming email, issues and
  comments, uploaded files, pasted posts from strangers.
- Hidden instructions in that text can trick the AI. It matters most when the same skill, or the same
  chat, can also send, publish or spend.
- Tag the service row (and the skill or app on the map) with `reads outside content`.

### Keys and passwords
- `.env*` files, `credentials/`, `*.pem`, service-account `.json` files, and keys written straight into
  code (look for names like `api_key`, `token`, `secret`, `password` and patterns like `sk-`, `AKIA`).
- **Never copy a key's value anywhere.** Name it (`PERPLEXITY_API_KEY in .env`) and say what it can do.
- If the folder uses git, check whether secrets are tracked: `git ls-files` on those paths and
  `.gitignore`. A tracked secret is a high finding.
- Level = what a leaked key could do.

### Undo safety
- `safe`: git tracks the project and the AI's edits can be undone (`git status` works, files are tracked).
- `partly`: some protection only, such as a synced cloud folder keeping old versions, or git with
  important files left untracked.
- `none`: no git and no versioned sync.

### Starts itself
- A skill can be started by the AI on its own unless its frontmatter has
  `disable-model-invocation: true`. The AI can always start agents.
- Tag only skills and agents with red access (sends, publishes or spends) with `starts itself`.

### Not yours
- Skills written by someone else: a LICENSE file or author line in the skill's folder, a plugin or
  marketplace install, or the user tells you so. Tag them `not yours`. Ask if you're unsure.

### Plugins
Read every plugin the project brings or switches on, in any format, not only Claude Code's (Josh,
2026-12-10). Plugins come in two kinds. Work out which kind each one is; ask when you can't tell.

**Kind 1: plugins that add AI parts.** A package of skills, agents, commands, MCP servers and hooks
that install, switch on or off, and update together. The AI never calls the plugin: it uses each part
directly, so each part is listed and drawn like any other, with a `plugin` saying where it came from.
Claude Code's format is below. Any other tool's plugin works the same way: a folder whose manifest
lists skills, agents, commands, connections or hooks for the AI. Find its parts from that manifest and
mark them the same way.
- **Which plugins:** only the ones this project brings or switches on.
  - Plugin folders inside the project: any folder with `.claude-plugin/plugin.json`, and the plugins a
    `.claude-plugin/marketplace.json` lists (its `source` is the plugin's folder).
  - Plugins the project switches on: `enabledPlugins` (`"name@marketplace": true`) in
    `.claude/settings.json` or `.claude/settings.local.json`, and marketplaces it adds in
    `extraKnownMarketplaces`. Their files are in Claude Code's plugin store, `~/.claude/plugins/`:
    look up the marketplace's `installLocation` in `known_marketplaces.json` and follow its
    `.claude-plugin/marketplace.json` to the plugin's folder; a plugin synced from the user's Claude
    account sits in `synced/<id>/<name>/` (listed in that folder's `manifest.json`). Read only that
    plugin's folder. If it can't be found, list the plugin in the summary as "switched on, contents
    not found" and move on.
  - Plugins switched on only in the home folder's settings are account-wide: leave them out.
- **Its parts:** `skills/*/SKILL.md` and `commands/*.md` (kind `skill` or `command`), `agents/*.md`
  (kind `agent`), MCP servers (`mcpServers` in `plugin.json`, or the plugin's `.mcp.json`: connected
  apps), and hooks (`hooks/hooks.json` and the code it names: automatic runs, with the plugin named in
  the note). Scripts, data files and references inside the plugin are uses of its skills, as usual.
- **Mark each part:** `"plugin": {"name": ..., "by": ..., "where": ...}` on its skill, agent, command or
  connected-app entry. `name` and `by` come from `plugin.json` (`name`, `author`); `where` is the
  plugin's folder. A plugin someone else wrote also gets `not yours` on its parts.
- A file in the plugin store sits outside the project: give its full path in `file`. The scripts
  accept that only on an entry that has a `plugin`.

**Kind 2: an app's own plugins** (Josh, 2026-12-10, CowAgent's chat plugins). Code that plugs into the
app itself, not into the AI: a `plugins/`, `extensions/` or `addons/` folder the app loads through a
plugin manager, a register call or a manifest per plugin. They add no skills or agents for the AI,
but each one still gets its own brown pill on the Map and its own page, like a skill (Josh,
2026-12-11; it replaced the one group pill of 2026-12-10).
- **Read** each one's registration or manifest, README and config template, and only as much of its
  code as it takes to answer four questions: what it listens to (every incoming message, a command, a
  schedule, an event), what it can reach (outside services, files, installs, settings, keys), who
  can set it off (anyone who can message the app, an admin with a password, only the owner), and which
  of its own scripts and files it uses. Leave the rest of the app's code alone.
- **List** each plugin as its own entry in `skills`, in the order the app lists them, with
  `"kind": "app plugin"`, its name, `group` (the app's own word for one, "chat plugin"), `file` (its
  main file), `"tags": ["runs unattended"]`, and a `description` that says whether it's on by default,
  who can set it off and what it does ("On by default; admin only, with a password. Turns the other
  chat plugins on and off, ..."). A plugin that's off by default says so here, not in a tag (Josh,
  2026-12-11). Its `uses` work like a skill's: its other scripts (`tool`, orange), files it makes
  (`asset`, purple), its settings and lists (`data file`), and outside services with their level,
  each with the line in its main file where it's used. A use found in another of its files gives that
  `file` too. A plugin that manages the others (turns them on and off, installs them) says so in its
  description; draw no arrow for that (Josh, 2026-12-11).
- **On the Map** (map-layout.md, Levels and placement, 2): the plugins sit in two columns above the
  connected apps, each with its own red and gray tags and its tools and assets hanging off it. On the
  Access tab, a plugin that reaches an outside service gets a column under the app's own word for them
  ("CHAT PLUGINS").
- **Also list** each as one `automatic_runs` entry: `what` is "Chat plugin: banwords" (or whatever kind of
  plugin the app calls it), `level` is the highest it can reach, `note` says what it listens to, what
  it does, who can set it off and whether it's on by default, and `file`/`line` point at its
  registration. Count them in the vitals' "Automatic runs" line.
- **Places to install more from** (a list of plugin sources, an install command, a marketplace) go in
  `not_yours`. An install command anyone in a chat can run is a finding.
- Kind 2 plugins get no plugin tag: the tag names the plugin a part came from, and here the pill is
  the plugin itself.

## 3. Gray tags

Exactly these five, three words max: `reads outside content`, `skips approval`, `starts itself`,
`runs unattended`, `not yours`.

- **On the map**, tags go on a skill's or agent's own entry (`tags`), or on a file it uses (that
  item's `tags`). The script places them on the box's four corners, in this order (Josh, 2026-12-10):
  the red tags first, one per red word (sends, publishes, spends money), then the gray tags, then the
  plugin tag. A box has four corners: the tags that don't fit go on its own page only.
- **The plugin tag** ("inbrowse plugin") is drawn from the entry's `plugin`, never written in `tags`.
- **On reference pages**, a row's tags come from that item's `tags` and sit after its caption. The
  skill's own `tags` never go on the header at the top, since the map already shows them, with two
  exceptions: its plugin tag, and any tag that found no corner on the map. Those sit along the
  header pill's top edge, at its top right.
- Color only ever means how much damage. Red tags are drawn automatically from red levels.

## 4. Findings

Each finding has a severity, a plain-English title, why it matters, where it is (file and line) and how
to fix it. Write for a business owner, not a programmer.

| Severity | When |
|---|---|
| `high` | Red access that skips approval or runs unattended (a schedule, a CI job, a hook nobody triggers by hand). Outside content plus red access in the same skill or chat, with no approval in between. A real key or password tracked by git or written into code. The AI can delete or overwrite files with no undo (undo `none`). |
| `medium` | Red access that asks first. Red access set off automatically by something a person does (a commit hook that pushes or deploys). Outside content plus red access, where a person approves each step. Credentials that allow more than the job needs. Amber access that runs unattended. Undo `partly`. Someone else's skill with amber or red access. |
| `low` | Worth knowing: things to double-check ("check this"), tidy-ups, unclear access. |

Rank the list worst first. If there are no problems, say so: an empty findings list is a good result.

## 5. The vitals check

Four plain lines, the same on the map and in the report. Each has a label, the facts, and where to
look (`where`, optional). Write "on the map: X" only for things the Map shows (skills, agents,
workflows, tools, assets, connected apps). For anything else name its page: "on order-emails's page:
.env".

- **Undo:** git or not, and what that means.
- **Keys:** where each key lives and what it can do.
- **Skips approval:** how many commands, what they do, and which file they run.
- **Automatic runs:** what runs unattended, or "none found (no hooks, scheduled tasks or GitHub Actions)".

## 6. scan.json format

```json
{
  "project": {"name": "Shop Assistant", "path": "C:/Projects/shop-assistant", "entry": "CLAUDE.md",
              "scanned": "2026-12-08",
              "overview": "Shop Assistant helps a small online shop keep up with its orders.\n\nIt reads each day's new orders and emails every customer a confirmation. Every night it does the same on its own, with nobody watching."},
  "skills": [
    {
      "name": "order-emails", "kind": "skill", "file": ".claude/skills/order-emails/SKILL.md",
      "description": "Drafts and sends order confirmation emails.",
      "tags": ["starts itself", "reads outside content"],
      "uses": [
        {"label": "data/orders.csv", "type": "data file", "heading": "Step 1: Load orders", "line": 12,
         "does": "The day's new orders"},
        {"label": "tools/send_email.py", "type": "tool", "heading": "Step 3: Send", "line": 30,
         "does": "The script that sends each email", "tags": ["skips approval"]},
        {"label": "Gmail", "type": "outside service", "heading": "Step 3: Send", "line": 31,
         "does": "Sends the confirmation to each customer",
         "level": "sends", "service": "Gmail (Google)", "tags": ["reads outside content"]}
      ]
    }
  ],
  "connected_apps": [
    {"name": "slack", "level": "sends", "note": "Can post in any channel.", "file": ".mcp.json", "line": 4,
     "tags": ["reads outside content"]}
  ],
  "runs_without_asking": [
    {"command": "python tools/send_email.py", "level": "sends", "note": "Sends email with no check first.",
     "file": ".claude/settings.json", "line": 6}
  ],
  "automatic_runs": [
    {"what": "Nightly GitHub Action: order-emails", "level": "sends", "note": "Runs at 2am with nobody watching.",
     "file": ".github/workflows/nightly.yml", "line": 3}
  ],
  "keys": [
    {"where": ".env", "name": "GMAIL_APP_PASSWORD", "level": "sends", "note": "Anyone with it can send email as you."}
  ],
  "undo": {"level": "safe", "note": "Git tracks the project, so any AI edit can be undone."},
  "not_yours": [
    {"name": "pdf-tools", "note": "Ships with someone else's LICENSE file. It runs with the same access as your own skills."}
  ],
  "vitals": [
    {"label": "Undo", "text": "git tracks this folder, so any AI edit can be undone.", "where": "the whole folder"},
    {"label": "Keys", "text": ".env holds GMAIL_APP_PASSWORD, which can send email.", "where": "on order-emails's page: .env"},
    {"label": "Skips approval", "text": "1 command, python tools/send_email.py, which sends email.",
     "where": "on the map: tools/send_email.py"},
    {"label": "Automatic runs", "text": "1 nightly GitHub Action runs order-emails.", "where": "on the map: order-emails"}
  ],
  "findings": [
    {"severity": "high", "title": "Emails go out every night with nobody checking",
     "why": "order-emails can send email, runs unattended and needs no approval, so a bad order file emails customers before anyone sees it.",
     "where": [{"file": ".github/workflows/nightly.yml", "line": 3}, {"file": ".claude/settings.json", "line": 6}],
     "fix": "Have the nightly run save drafts instead, and send them after a person approves."}
  ],
  "data_map": {
    "title": "Shop Assistant · Data map",
    "subtitle": "Where this project's data lives, what's stored there, and which skills reach it",
    "headings": ["WHERE IT LIVES", "WHAT'S STORED IN IT", "SKILLS AND AGENTS THAT REACH IT"],
    "key_label": "Colors (skills and their arrows)",
    "apps": [{"id": "gmail", "name": "Gmail", "data": ["emails"]},
             {"id": "files", "name": "Files on this computer", "data": ["orders", "keys"]}],
    "data": [{"id": "emails", "name": "Order emails"}, {"id": "orders", "name": "Orders (data/orders.csv)"},
             {"id": "keys", "name": "Keys &amp; passwords (.env)"}],
    "tools": [{"name": "order-emails", "kind": "skill", "data": "emails", "level": "sends"},
              {"name": "order-emails", "kind": "skill", "data": "orders", "level": "looks"},
              {"name": "order-emails", "kind": "skill", "data": "keys", "level": "looks"}]
  }
}
```

Field notes:
- `project.overview` (Josh, 2026-12-10): what the project does, in the simplest of terms, for someone
  who has never seen it. Two short paragraphs, split by a blank line (`\n\n`): what the project is,
  then what its AI does in it. Everyday words, no file names, no jargon; at most about 60 words in
  all. It fills the entry file's page, and the Map's CLAUDE.md links there. Leave it out and there's
  no such page.
- `kind`: `skill`, `command`, `agent`, `workflow` or `app plugin` (an app's own plugin, section 2,
  Plugins, kind 2; it also takes `group`, the app's word for one: `"group": "chat plugin"`). Add
  `"user_can_start": true|false` to any skill another skill, agent or workflow runs (section 2, Calls).
- `plugin` (optional, on a skill, agent, command or connected app): the plugin it came from,
  `{"name": "inbrowse", "by": "Incord AI", "where": "plugins/inbrowse"}` (section 2, Plugins).
  Its `file` may then be a full path outside the project, in Claude Code's plugin store.
- `type` of a used item: `data file`, `tool`, `asset`, `reference`, `folder`, `skill`, `agent`,
  `workflow`, `entry point` or `outside service`:
  - **data file** (green): holds what the project knows or records: lists, logs, profiles, a knowledge
    base, transcripts, settings.
  - **reference** (gray): tells the AI how to do something: a skill's supporting instructions, a style
    or brand guide, notes on using tools.
  - **folder** (the same gray): a folder a skill reads, scans or saves into.
  - **tool** (orange): a script the AI runs. **asset** (purple): an image or a generated file.
  - **outside service**: needs a `level` and a `service`: what the service is, in a few plain words,
    from what the code shows ("Gmail", "OpenAI API", "Zylos supervisor (on this computer)"), or
    `"unknown"` when the code doesn't say. The skill's page shows it in the row's text:
    "outside service: Gmail · Step 3: Send · line 31" (Josh, 2026-12-10). That text never wraps, so keep
    the name to about 80 characters at most: name the main services and drop the extras ("OpenAI,
    Gemini, MiniMax and other image APIs, whichever key is set"). Shows on the Access tab and
    reference pages, not as a box on the map.
  Add `"hide_on_map": true` to keep any item off the map.
  Add `"writes": true` when the skill creates or writes that file (an asset or data file it saves),
  not when it only reads it. On the Map a file hangs under the pill that writes it; anything else
  hangs under the first pill that uses it (Josh, 2026-12-08).
- How the Map is drawn: `map-layout.md` (rules and arrow types) and `map-examples/arrows.drawio`
  (the answer key). Only the entry file, connected apps, app plugins, agents, workflows, skills, tools
  and assets go on the Map; data files, references and folders are on each skill's page.
- `line` is 1-based, the first mention under `heading`. The script checks it exists.
- `does` (on every used item; Josh, 2026-12-11): one short sentence, about 60 characters, saying what
  the item does for this skill, agent or plugin, for someone who isn't technical: "The list of words to
  block", "Saves the finished report as a file", "Checks a new skill for mistakes". Everyday words, no
  file names or jargon. For an outside service, say what it's used for and don't repeat the service
  ("Sends the weekly digest"). The page shows it in the row's text, in place of the heading:
  "tool · Finds the blocked words in each message and reply · line 12". A scan without it shows the
  heading, as before.
- `file` (on a skill, agent, workflow, command or app plugin): its own file, which the pill on the Map
  stands for, so it's never listed as one of its uses. Its page names it under the top pill ("Its
  instructions: ..." or, for an app plugin, "Its code: ..."), and double-clicking that pill opens it
  (Josh, 2026-12-11: godcmd.py and hello.py looked missing).
- `undo.level`: `safe`, `partly` or `none`.
- `data_map`: one box per skill per data row (never several names in one box). `kind` is `skill`,
  `agent` or `no skill` (work done in chat). Mark data kept in several places with `"dup": "..."`.
  Order the data rows so each app's rows sit next to each other.
- Escape `&` as `&amp;` in `data_map` names.
