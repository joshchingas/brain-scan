# brain-scan

**See everything your AI can reach, and what's risky about it, in one scan.**

![brain-scan maps a Claude Code project from CLAUDE.md out, and its report points to the exact line to fix](https://raw.githubusercontent.com/joshchingas/brain-scan/main/images/cover.png)

**Free and open source (MIT). [Install it](#install) in a minute.**

brain-scan is a skill for Claude Code, Cowork in the Claude desktop app, and other AI assistants that
can work in your folders. Point it at a project folder and
it maps every skill, agent and connection in it, colors each one by how much damage it could do, and
writes a short report of what to fix, worst first.

## Why use it

Coding with Claude piles up comprehension debt fast. Claude writes faster than you can read, and
before long you don't know what your own project does. Stop wondering what Claude is doing with your
CLAUDE.md and other .md files, skills, agents, tools, files and hooks. brain-scan maps Claude's setup
from the root, starting at CLAUDE.md and branching out from there.

**Your AI only knows what you give it.** Writing the instructions is the easy part. The hard part is
your data: scattered across apps, messy, always changing and too big to hand over all at once.
brain-scan's Data map shows you three things about every piece of it:

- **Where it lives:** Gmail, a Google Sheet, a website, a folder on your computer.
- **What's there:** orders, emails, customer lists, logs, keys and passwords. It also points out the
  same data kept in more than one place.
- **What touches it:** every skill and agent that reaches it, colored by what it does. Green only
  looks, amber changes it, and red sends it, publishes it or spends money with it.

You can't give your AI the right context until you know where it lives and what's already reaching
for it.

**Trust, safety and cost once it's live.** Once your setup is running, you need to know which corners
of your project start themselves, spend money, send things or change things.

- **Hidden instructions:** a web page, an email or an uploaded file can carry instructions meant for
  your AI. brain-scan tags everything that reads outside content, and it flags it hard when the same
  skill can also send, publish or spend with nobody approving.
- **Permissions:** what's allowed to run without asking, and which keys can do more than the job
  needs. It names each key and never copies its value.
- **Things running on their own:** hooks, schedules and GitHub Actions that run with nobody watching,
  and skills Claude can start by itself.
- **Cost:** every paid API and AI model call is marked red, so you can see what spends money each
  time it runs, and what's spending it while nobody's watching.

It's built for people working in project folders, in Claude Code or in Cowork in the Claude desktop
app.

You make the call. brain-scan shows you what it found and why it flagged it, and you decide what
matters for your project. When something looks off, the report points to the exact line in question.
Read it, then ask Claude how to fix or trim it to save tokens, time or money.

## What you get

Two files, in a `brain-scan` folder inside your project:

- **A map** (`brain-scan.drawio`) with these tabs:
  - **Map:** CLAUDE.md, the apps it connects to, and every agent, workflow and skill, with the
    scripts and files each one runs or makes. If the project is an AI app with plugins of its own
    (a chat bot's add-ons, for example), each plugin gets its own pill too. Ends with a **Vitals check**:
    undo safety, keys and passwords, what skips approval, and what runs on its own.
  - **Access:** each outside service (email, sheets, websites, paid APIs) and which skill can touch it.
  - **Data map:** where your data lives, what's stored there, and what reaches it.
  - **CLAUDE.md:** what your project does, in the simplest terms. Click CLAUDE.md on the Map.
  - **One page per skill, agent or plugin:** everything it uses, in order, what each one does there
    in plain words, and the line number in its file. Double-click any row, or the pill at the top,
    to open the file at that line.
- **A report** (`findings.html`): each problem with why it matters, where it is, and how to fix it.
  Its **Open the map in draw.io** button opens the map in your browser. The map travels inside the
  link, so nothing is uploaded.

When a scan finishes in VS Code, the map opens right there, and double-clicking a pill or row opens
the file at that line. In the desktop app, the report opens in your browser instead. A browser can't
open your files, so to jump from the map to the exact line, open the map in VS Code.

### See it on an example project

These are real brain-scan results for a made-up online shop with a few skills, an agent, a nightly
job and connections to Gmail and Google Sheets.

**The Map:** everything branching from CLAUDE.md. Red tags mark what sends or spends; gray tags mark
what makes it risky.

![The Map: CLAUDE.md, its connected apps, and every agent, workflow and skill with the tools and files each one uses](https://raw.githubusercontent.com/joshchingas/brain-scan/main/images/example-map.png)

**The Data map:** where the data lives, what's in it, and which skill or agent reaches it.

![The Data map: Gmail, Google Sheets, the web and local files, what each holds, and which skill touches it](https://raw.githubusercontent.com/joshchingas/brain-scan/main/images/example-data-map.png)

**The Access tab:** every outside service and which skill can touch it, plus keys, automatic runs and
undo safety.

![The Access tab: services by skill, colored by what each can do](https://raw.githubusercontent.com/joshchingas/brain-scan/main/images/example-access.png)

**The report:** what to fix, worst first, with the file and line for each problem.

![The findings report: risk counts, the vitals check, and findings with the exact file and line](https://raw.githubusercontent.com/joshchingas/brain-scan/main/images/example-findings.png)

## How to read the map

- **Color means how much damage something can do.** Green only looks. Amber changes things. Red sends,
  publishes or spends money.
- **Gray tags name what can make it risky:**
  - **reads outside content:** text from strangers can reach the AI (web pages, emails, uploads)
  - **skips approval:** the settings let it run with no approval step
  - **starts itself:** the AI can start it on its own
  - **runs unattended:** runs on a schedule or a trigger, with nobody watching
  - **not yours:** someone else wrote it
- **A plugin tag** ("inbrowse plugin") shows that a skill, agent or app came from a plugin your
  project brings or switches on. Its parts install, switch off and update together.
- **Brown pills** are an app's own plugins, in two columns above the connected apps. Each one has its
  own tags and its own page, like a skill.

## What you need

- An AI assistant that can read the files on your computer: **Claude Code**, or **Cowork in the
  Claude desktop app** (Mac or Windows). It won't work in a plain chat, or in Cowork on the web, a
  phone or an iPad, because those can't see the folders on your computer.
- **Python 3** for Claude Code (free from python.org). brain-scan tells you if it's missing. Cowork
  already has it.
- Something to open the map, all free:
  - app.diagrams.net in any browser, no account needed
  - the draw.io desktop app
  - VS Code with the Draw.io Integration extension. With its Code Link setting on, double-clicking a
    row opens the file at that line.

## Install

brain-scan is free. Get `brain-scan_v2.zip` from the
[Releases page](https://github.com/joshchingas/brain-scan/releases). The same zip works in both places.

**Claude Code.** Pick one:

- **Download:** unzip it and copy the whole `brain-scan` folder into `.claude/skills/`.
- **Clone:** from your project folder, run
  `git clone https://github.com/joshchingas/brain-scan.git .claude/skills/brain-scan`.
  Run `git pull` in that folder later to update.

Put it in `.claude/skills/` inside a project to use it there only, or in your home folder's
`.claude/skills/` to use it in every project.

**Claude desktop app (Cowork).** Upload the zip as you downloaded it, without unzipping it: click
**Plugins** in the sidebar, then **Add**, then **Upload plugin**, and pick the zip. (Older versions of
the app: Customize > Skills, **+**, **Upload a skill**.) Skills need code execution: in Settings >
Capabilities, turn on **Code execution and file creation** if it's off.

## Run it

In Claude Code, type `/brain-scan`, or just ask: *"scan my AI setup"* or *"what can my AI access?"*

In the desktop app, start a new task, click **Add folder** under the message box and pick your
project folder, then ask the same thing. The map and report are saved in a `brain-scan` folder
inside the folder you picked.

- To scan a different folder: `/brain-scan C:\path\to\project`
- To keep the results out of the project, ask for them somewhere else. brain-scan then saves them
  to the folder you name.

Each scan replaces the last one, so after you fix something, scan again to see it change.

## What it never does

- **It never changes your project.** It reads your files and writes only its own results.
- **It never copies a password or key.** It names a key and says what it can do, nothing more.
- **It connects to nothing.** No logins, no API calls, no testing your keys. It judges from your
  files, so running it costs nothing.
- **It scans one project folder only,** not the rest of your computer or your AI account's settings.
- **It doesn't guess high.** When the evidence is unclear, it marks the item "check this" and says why.

## Feedback

Questions, bugs or ideas? [Open an issue](https://github.com/joshchingas/brain-scan/issues). I read
every one.

---

Built by Josh Chingas. Free and open source under the [MIT License](LICENSE).
