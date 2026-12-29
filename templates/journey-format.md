# journey.json format

Full working examples are in `examples/`. The businesses are fictional: copy the
shape, never the facts.

```json
{
  "client": "Business name",
  "service": "The service or job being mapped",
  "stages": [
    {
      "id": "new-lead",
      "name": "New Lead",
      "goal": "What this stage achieves",
      "owner": "One role",
      "triggers": ["Observable event that starts the stage"],
      "actions": [
        {"text": "Create the contact", "by": "system"},
        {"text": "Reply to the lead", "by": "ai", "agent": "front-desk"},
        {"text": "Call back if asked", "by": "human"}
      ],
      "moves_on_when": "A yes or no test",
      "if_stuck": "When it counts as stalled, and what happens",
      "kpis": [
        {"name": "Speed to lead", "formula": "Median time from lead created to first reply",
         "source": "CRM", "target": "Set with client"}
      ]
    }
  ],
  "ai_agents": [
    {
      "id": "front-desk",
      "name": "Front Desk Agent",
      "area": "operations",
      "replaces": "The repeating work it takes over",
      "trigger": "What starts it",
      "does": "Its job in one line",
      "hands_off_when": "Specific cases that go to a person",
      "never_does": "Hard limits",
      "needs": "What must be ready before it can be built",
      "build_phase": 1
    }
  ],
  "repeating_tasks": [
    {"task": "First reply to leads", "area": "operations", "times_per_week": 40,
     "minutes_each": 6, "verdict": "replace", "agent": "front-desk", "why": "One line"}
  ],
  "blueprint": {
    "prepared_on": "Date, or leave empty",
    "pain_points": [
      {"said": "What the client told you", "causes": "What it leads to", "where": "Stage"}
    ],
    "needs_from_client": ["Access or decision needed"],
    "bottleneck": "The one problem that costs the most",
    "first_agent": "front-desk",
    "best_path": "Frameworx",
    "path_reason": "One sentence",
    "fixes": [
      {"fix": "What to change", "solves": "Problem the client named",
       "who": "One owner", "when": "Date or To confirm"}
    ],
    "tools": [
      {"name": "Tool", "used_for": "Its job", "monthly_cost": null,
       "decision": "keep", "why": "One line"}
    ],
    "next_step": "One action"
  },
  "marketing_plan": {
    "big_idea": "How customers arrive, in one or two sentences",
    "doors": [
      {"name": "Door name", "goal": "The promise", "why": "Why it matters [1]",
       "actions": [{"when": "Week 1", "do": "Action", "who": "One owner"}],
       "track": "Monthly number", "rules": "The rule that applies"}
    ],
    "partner_tiers": [{"tier": "A", "who": "Who they are", "contact": "How often"}],
    "months": [
      {"goal": "Goal of month 1", "tasks": [{"door": "Door name", "task": "Task"}]}
    ],
    "ad_messages": [{"audience": "Who", "channel": "Where", "message": "Words"}],
    "budget": [{"item": "What", "amount": "Amount or To confirm", "starts": "When"}],
    "agreed_result": "What counts, how many and by when, or To confirm",
    "sources": [{"id": 1, "text": "Source name", "url": "https://..."}]
  },
  "open_questions": ["What the client still needs to confirm"]
}
```

| Field | Allowed values |
|---|---|
| `by` | `human`, `system`, `ai` |
| `area` | `marketing`, `operations`, `kpi` |
| `verdict` | `replace`, `assist`, `human` |
| `best_path` | `Frameworx`, `Crewworx`, `Mentorworx`, `Leadworx` |
| `decision` | `keep`, `connect`, `cancel` |
| `first_agent` | an AI agent id, or `null` if none is needed yet |
| `monthly_cost` | a number, or `null` when unknown |
| `build_phase` | `1` build first, `2` next, `3` later |
| `times_per_week`, `minutes_each` | a number, or `null` when unknown |

`marketing_plan` is added by `leadworx-planner`. It needs 2 to 6 doors and
exactly 3 months. A task that covers every door uses `"All"`.

`blueprint` is added last, by `blueprint-writer`. It needs 3 to 8 fixes.

Every AI agent must cover at least one task in `repeating_tasks`.

The drawing script needs every stage to have at least one trigger, action and
KPI, so `--check` only passes after `ai-agent-architect` has finished.
