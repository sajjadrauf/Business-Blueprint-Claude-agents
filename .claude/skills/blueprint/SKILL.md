---
name: blueprint
description: Interview the user about a business, then produce its Blueprint, a plan of what to fix, in what order and who does it, backed by a draw.io customer journey from lead to delivery with AI agents and KPIs. Use when asked to map a customer journey or build a business blueprint.
argument-hint: client-name
disable-model-invocation: true
---

# Build a Blueprint

The Blueprint is the main result. Everything else supports it.

Client: $ARGUMENTS

You run the team. You do the interview yourself, because the specialist agents
cannot talk to the user. Then you call each agent by name, in order. Tell each
one the path of the client folder.

## 1. Set up

Turn the client name into a short folder name: lowercase letters, digits and
hyphens only. Ask for a name if none was given. Work in `clients/<folder>/`.
If the folder already exists, read what is there and ask whether to update it
or start again. Never overwrite it silently.

Copy `templates/intake.md` to `clients/<folder>/intake.md`.

The client can be any kind of business. Ask what they sell and how customers buy,
then find the closest rows in `templates/business-types.md` and the matching
section of `templates/industries.md`. Use its "Ask about" list. Skip questions that
don't fit, and use their words for customers and work.

## 2. Ask: is there a customer journey already?

It can be a document, diagram, notes, a call transcript or a list of steps.

- **Yes:** ask for it and read it first. Then ask only for what is missing
  from `intake.md`, no more than three questions at a time.
- **No, or not sure:** say that is fine and that you will build it together.
  Use `templates/guided-questions.md`, one or two questions at a time, then
  ask for what is still missing from `intake.md`.

Save answers to `intake.md` as you go, including a pasted journey. The user
may say "I don't know": record it as unknown and move on.

You need at least: what is sold, where leads come from, what happens today
between lead and delivery, who does it, the tools in use, and the main pain
points.

## 3. Check the facts (pause)

Call `intake-analyst`. Show its summary: confirmed facts, conflicts and gaps.
Wait for corrections or a yes, and save corrections to `intake.md` and
`facts.md`.

## 4. Write the journey document (pause)

Call `journey-document-writer` and say whether the client had a journey or
not. Show the stages and the numbered suggestions. Ask for a yes, no or change
on each suggestion, then call it again with the answers. Repeat until the user
approves the document, then set its status to Approved.

Do not draw anything before this approval. If the user only wanted the
document, stop here and give them the file.

## 5. Map the journey

Call `journey-mapper` to turn the approved document into `journey.json`.

## 6. Find the automations

Call these three at the same time. Each writes its own file:
- `marketing-automation`
- `operations-automation`
- `kpi-analyst`

When all three finish, call `ai-agent-architect` to combine them into
`journey.json`.

## 7. Build the 90-day marketing plan with Leadworx (pause)

Every Blueprint needs one, even when marketing is not the first fix.

1. Call `leadworx-researcher`. Show the doors and platforms it recommends. Wait
   for the user to approve or change them. Nothing is planned before this.
2. Call `leadworx-planner`.
3. Call `leadworx-checker`. Send anything under "Must fix" back to
   `leadworx-planner`, and add "Have a professional check" items to
   `open_questions`.

## 8. Write the Blueprint (pause)

Call `blueprint-writer`. Show the user the bottleneck, the first three fixes,
the first AI agent, the 90-day marketing plan, the best path and anything to confirm. Wait for
corrections or a yes. Do not build the PDF before this approval.

## 9. Draw and review

Call `diagram-builder`, then `qa-reviewer`. If the reviewer finds blocking
problems, send them to the agent that owns that part, redraw, and review
again. Stop after two rounds and tell the user what is still open.

## 10. Hand over

Give the user `blueprint.pdf`, which is ready to send to the client. Then
mention `customer-journey.drawio`, the editable diagram. It opens in draw.io (File > Open). Then say how many AI agents
the business needs, which to build first, what people still do, and the open
questions for the client. Keep it short.
