# Business Blueprint Claude Agents

A team of Claude agents that turns an interview with any business owner into a **Blueprint**: a
plain-English plan of what to fix, in what order, and who should do it. It is
backed by a draw.io customer journey from lead to delivery and a plan for the
AI agents that put the business on autopilot.

**Jump to:** [Install](#install) | [Make your first Blueprint](#make-your-first-blueprint) | [The team](#the-team) | [What you get](#what-you-get) | [Get updates](#get-updates) | [Fix a problem](#if-something-goes-wrong)

## Install

You only do this once. After that, making a Blueprint starts with one command.

### Before you start

You need:

- A paid Claude account (Pro, Max, Ultra, Team or Enterprise) or a Claude
  Console account. The free plan does not include Claude Code.
- A Mac with macOS 13 or newer, Windows 10 or newer, or Linux.
- Python 3.9 or newer.

### Mac or Linux

Open **Terminal**. On a Mac, press Command + Space, type `Terminal` and press
Enter. Paste one step at a time.

**1. Install Claude Code**

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

Close Terminal, open it again, and check:

```bash
claude --version
```

You should see a version number.

**2. Check Python**

```bash
python3 --version
```

If a Mac offers to install developer tools, accept and wait for it to finish. If
the version is older than 3.9, get a new one from
[python.org](https://www.python.org/downloads/).

**3. Download the agents**

```bash
cd ~
git clone https://github.com/sajjadrauf/Business-Blueprint-Claude-agents.git
cd Business-Blueprint-Claude-agents
```

**4. Install the PDF library**

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

**5. Test it**

```bash
python3 scripts/build_pdf.py examples/home-services/journey.json
```

You should see `Wrote examples/home-services/blueprint.pdf`. Installation is done.

### Windows

Install these first:

- [Python](https://www.python.org/downloads/). Tick **Add python.exe to PATH** in
  the installer.
- [Git for Windows](https://git-scm.com/downloads/win)

Open **PowerShell** from the Start menu. Paste one step at a time.

**1. Install Claude Code**

```powershell
irm https://claude.ai/install.ps1 | iex
```

Close PowerShell, open it again, and check:

```powershell
claude --version
```

**2. Download the agents**

```powershell
cd ~
git clone https://github.com/sajjadrauf/Business-Blueprint-Claude-agents.git
cd Business-Blueprint-Claude-agents
```

**3. Install the PDF library**

```powershell
python -m pip install -r requirements.txt
```

**4. Test it**

```powershell
python scripts/build_pdf.py examples/home-services/journey.json
```

You should see a line that starts with `Wrote`. Installation is done.

## Make your first Blueprint

**1. Open the folder and start Claude**

Mac or Linux:

```bash
cd ~/Business-Blueprint-Claude-agents
source .venv/bin/activate
claude
```

Windows:

```powershell
cd ~/Business-Blueprint-Claude-agents
claude
```

The first time, Claude opens your browser so you can sign in. It may also ask
whether you trust this folder.

**2. Start the interview**

```
/blueprint client-name
```

**3. Answer the questions.** Paste notes or an existing journey if you have one.
If not, say so and the agents build it with you. Leave out personal details about
the client's customers or patients.

**4. Approve each step:** the facts, the journey, the marketing doors, then the
Blueprint.

**5. Find your files** in `clients/client-name/`:

- `blueprint.pdf`: send this to the client
- `customer-journey.drawio`: edit this at [draw.io](https://app.diagrams.net)

Client files stay on your computer. Git ignores that folder, so back it up
somewhere private.

## Any kind of business

The agents start from how a business sells and delivers, not from its industry:
quote then job, appointment, case or project, online store, walk-in, business to
business, agent or broker, program or membership. See
`templates/business-types.md`.

`templates/industries.md` adds a guide for home services, law firms, coaching,
real estate, healthcare, trucking, restaurants and shops, online stores and
business to business. Each covers usual stages, repeating work, marketing doors,
KPIs, rules to check and what AI must never do. The last section handles any
other business. Add your own as you learn.

## The team

| Agent | Job |
|---|---|
| `intake-analyst` | Separates confirmed facts from conflicts and gaps |
| `journey-document-writer` | Organizes the client's journey, or builds one with them from scratch |
| `journey-mapper` | Turns the approved document into stages, triggers, actions, exit rules and stall recovery |
| `marketing-automation` | Finds repeating marketing and follow-up work |
| `operations-automation` | Finds repeating admin, booking and delivery work |
| `kpi-analyst` | Defines KPIs for each stage and finds reporting work |
| `ai-agent-architect` | Works out how many AI agents are needed, places them in the journey and sets the build order |
| `leadworx-researcher` | Finds how customers arrive (the "doors") and which platforms to start with |
| `leadworx-planner` | Writes the 90-day marketing action plan |
| `leadworx-checker` | Checks statistics, claims, consent and advertising rules |
| `blueprint-writer` | Writes the Blueprint: bottleneck, fixes in order, tools, first AI agent, best path |
| `diagram-builder` | Builds the client PDF and the draw.io file |
| `qa-reviewer` | Checks the result against the client's facts |

## What you get

**The Blueprint** (`blueprint.pdf`), ready to send. It holds the complete
solution: pain points, fixes in order, customer journey, 90-day marketing
plan, automations, AI agents, tools, KPIs, open questions and a button that opens the diagram in
draw.io. The link carries the diagram inside it, so there is nothing to upload.
Anyone with the PDF can open it.

**A journey document** (`journey-document.md`) in plain language. Suggested steps
are marked until the client says yes or no.

**A draw.io file.** The draw.io file has seven pages:

1. **Blueprint**: the one-page summary
2. **Customer Journey**: every stage with triggers, actions, who does each one,
   when it moves on, what happens if it stalls, and KPIs
3. **90-Day Marketing Plan**: doors, tasks by month, budget and agreed result
4. **Autopilot Plan**: how many AI agents the business needs, the build order,
   what must be ready first, and what people still do
5. **AI Agents**: what each agent replaces, its trigger, handoff and limits
6. **Repeating Tasks**: hours a week, and whether AI replaces, assists or stays out
7. **KPIs and Questions**: formulas, data sources, targets and client questions

Finished examples, all with made-up businesses and numbers:

- `examples/home-services/`: quote, then job
- `examples/online-store/`: orders shipped to customers
- `examples/pi-practice/`: appointments with referral partners. Its
  `leadworx-plan.md` summarizes the High Level Worx PI deck

## Change it

- Edit an agent's instructions in `.claude/agents/`.
- Add or edit industry guides in `templates/industries.md`.
- Add business types in `templates/business-types.md` and marketing ideas in
  `templates/marketing-method.md`.
- Edit the interview questions in `templates/intake.md` and
  `templates/guided-questions.md`.
- After changing a `journey.json`, redraw it:
  `python3 scripts/build_drawio.py clients/client-name/journey.json`
  `python3 scripts/build_pdf.py clients/client-name/journey.json`
- To link to your own shared diagram, add `--diagram-link "https://..."` to the
  second command.
- Run the tests: `python3 -m unittest discover tests`

## Use your own brand

Change the name, colors and links in `scripts/brand.py`, and replace `logo.png`
and `logo-small.png` in `assets/`. If your logo has a different shape, change
`LOGO_RATIO` too.

## Get updates

```bash
cd ~/Business-Blueprint-Claude-agents
git restore examples
git pull
```

The second line resets the sample files, which the install test changes.

If you changed any agents or templates yourself, save a copy first.

## If something goes wrong

| What you see | What to do |
|---|---|
| `claude: command not found` | Close and reopen the terminal. Still there? See [Claude's install help](https://code.claude.com/docs/en/troubleshoot-install) |
| `/blueprint` is not found | You are in the wrong folder. Close Claude, run the `cd` command above, and start `claude` again |
| `No module named 'reportlab'` | Mac or Linux: run `source .venv/bin/activate`, then start `claude` again. Windows: repeat step 3 |
| `externally-managed-environment` | Run all three commands in Mac step 4, starting with `python3 -m venv .venv` |
| `python3` is not found on Windows | Tell Claude: "use python instead of python3" |
| "Fix these before making the PDF" | Ask Claude to fix the items listed, then build again |
| The draw.io button does not open | Open `customer-journey.drawio` at [draw.io](https://app.diagrams.net) instead |

Need help? [Join the High Level Worx community](https://member.highlevelworx.com/).

## Client data

This repo is public. Files in `clients/` are ignored by Git, so client work stays
on your computer. Do not remove that rule from `.gitignore`.

## License

The code, agents and templates are free to use under the [MIT License](LICENSE).
The High Level Worx name and logo are not included in that license. If you use
this for your own business, change `scripts/brand.py` and the files in `assets/`.
Poppins is licensed under the Open Font License in `assets/fonts/OFL.txt`.

Made by [High Level Worx](https://highlevelworx.com).
[Join the community](https://member.highlevelworx.com/).
