# Business Blueprint Claude Agents

A team of Claude agents that turns an interview with any business owner into a **Blueprint**: a
plain-English plan of what to fix, in what order, and who should do it. It is
backed by a draw.io customer journey from lead to delivery and a plan for the
AI agents that put the business on autopilot.

## Use it

You need [Claude Code](https://code.claude.com/docs) and Python 3.9 or newer. Install
the PDF library once: `python3 -m pip install -r requirements.txt`

1. Open this folder in Claude Code.
2. Type `/blueprint client-name`.
3. Share an existing journey or notes. If there is none, say so and the agents
   build the journey document with you, step by step.
4. Confirm the facts, then approve the journey document.
5. Approve the marketing doors and platforms.
6. Confirm the bottleneck, fixes and best path.
7. Send `clients/client-name/blueprint.pdf` to the client. Edit the diagram,
   `customer-journey.drawio`, in [draw.io](https://app.diagrams.net).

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
- Change the logo, colors, community link or its wording in `scripts/brand.py`.
  Logo files are in `assets/`. Headings use Poppins (open font license included).
- Run the tests: `python3 -m unittest discover tests`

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
