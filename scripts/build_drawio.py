#!/usr/bin/env python3
"""Turn a journey.json file into an editable draw.io diagram (and SVG preview).

Usage:
    python3 scripts/build_drawio.py clients/<client>/journey.json
    python3 scripts/build_drawio.py clients/<client>/journey.json --check

Writes customer-journey.drawio and customer-journey-preview.svg beside the
JSON file. --check only validates. Standard library only.
"""
import argparse
import json
import math
import re
import sys
import textwrap
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import brand  # noqa: E402

AREAS = {"marketing": "Marketing", "operations": "Operations", "kpi": "KPI and Reporting"}
DOERS = {"human": "Team", "system": "System", "ai": "AI agent"}
PATHS = ("Frameworx", "Crewworx", "Mentorworx", "Leadworx")
TOOL_DECISIONS = {"keep": "Keep", "connect": "Connect", "cancel": "Cancel"}
PHASES = {1: "1. Build first", 2: "2. Build next", 3: "3. Build later"}
VERDICTS = {"replace": "AI replaces", "assist": "AI assists", "human": "Keep human"}

COLORS = brand.COLORS
COL_W, GUTTER, LANE_W, PAD, TOP = 290, 80, 120, 14, 120


# ---------------------------------------------------------------- validation
def _blank(value):
    return not isinstance(value, str) or not value.strip()


def validate(data):
    """Return a list of problems in plain words. Empty means ready to draw."""
    if not isinstance(data, dict):
        return ["The file must hold one JSON object."]
    errors = []
    for key in ("client", "service"):
        if _blank(data.get(key)):
            errors.append(f"'{key}' is missing.")
    for key in ("stages", "ai_agents", "repeating_tasks", "open_questions"):
        if not isinstance(data.get(key), list):
            errors.append(f"'{key}' must be a list.")
    if errors:
        return errors

    stages, agents = data["stages"], data["ai_agents"]
    for name, group in (("stages", stages), ("ai_agents", agents),
                        ("repeating_tasks", data["repeating_tasks"])):
        if any(not isinstance(item, dict) for item in group):
            return [f"Every item in '{name}' must be an object."]
    if len(stages) < 2:
        errors.append("At least two stages are needed.")

    stage_ids = [s.get("id") for s in stages]
    agent_ids = [a.get("id") for a in agents]
    for label, ids in (("stage", stage_ids), ("AI agent", agent_ids)):
        if any(_blank(i) for i in ids):
            errors.append(f"Every {label} needs an id.")
        elif len(ids) != len(set(ids)):
            errors.append(f"Two {label}s share the same id.")

    used = set()
    for s in stages:
        where = f"Stage '{s.get('name') or s.get('id')}'"
        for key in ("name", "goal", "owner", "moves_on_when", "if_stuck"):
            if _blank(s.get(key)):
                errors.append(f"{where}: '{key}' is missing.")
        triggers = s.get("triggers")
        if not isinstance(triggers, list) or not triggers or any(map(_blank, triggers)):
            errors.append(f"{where}: needs at least one trigger.")
        actions = s.get("actions")
        if not isinstance(actions, list) or not actions:
            errors.append(f"{where}: needs at least one action.")
            actions = []
        for n, a in enumerate(actions, 1):
            if not isinstance(a, dict) or _blank(a.get("text")):
                errors.append(f"{where}, action {n}: 'text' is missing.")
                continue
            if a.get("by") not in DOERS:
                errors.append(f"{where}, action {n}: 'by' must be human, system or ai.")
            if a.get("by") == "ai":
                if a.get("agent") not in agent_ids:
                    errors.append(f"{where}, action {n}: unknown AI agent '{a.get('agent')}'.")
                used.add(a.get("agent"))
        kpis = s.get("kpis")
        if not isinstance(kpis, list) or not kpis:
            errors.append(f"{where}: needs at least one KPI.")
            kpis = []
        for n, k in enumerate(kpis, 1):
            for key in ("name", "formula", "source", "target"):
                if not isinstance(k, dict) or _blank(k.get(key)):
                    errors.append(f"{where}, KPI {n}: '{key}' is missing.")

    for a in agents:
        where = f"AI agent '{a.get('name') or a.get('id')}'"
        if a.get("area") not in AREAS:
            errors.append(f"{where}: 'area' must be marketing, operations or kpi.")
        for key in ("name", "replaces", "trigger", "does", "hands_off_when", "never_does", "needs"):
            if _blank(a.get(key)):
                errors.append(f"{where}: '{key}' is missing.")
        if a.get("area") != "kpi" and a.get("id") not in used:
            errors.append(f"{where}: no stage action uses it.")
        if a.get("build_phase") not in PHASES:
            errors.append(f"{where}: 'build_phase' must be 1, 2 or 3.")
        if not any(t.get("agent") == a.get("id") for t in data["repeating_tasks"]):
            errors.append(f"{where}: takes over no repeating task, so it is not needed.")

    for n, t in enumerate(data["repeating_tasks"], 1):
        where = f"Repeating task {n}"
        if _blank(t.get("task")):
            errors.append(f"{where}: 'task' is missing.")
        if t.get("area") not in AREAS:
            errors.append(f"{where}: 'area' must be marketing, operations or kpi.")
        if t.get("verdict") not in VERDICTS:
            errors.append(f"{where}: 'verdict' must be replace, assist or human.")
        if t.get("verdict") in ("replace", "assist") and t.get("agent") not in agent_ids:
            errors.append(f"{where}: unknown AI agent '{t.get('agent')}'.")
        for key in ("times_per_week", "minutes_each"):
            v = t.get(key)
            if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float))
                                  or not math.isfinite(v) or v < 0):
                errors.append(f"{where}: '{key}' must be a number, or null if unknown.")
    if "blueprint" in data:
        errors += validate_blueprint(data["blueprint"], agent_ids)
    if "marketing_plan" in data:
        errors += validate_marketing(data["marketing_plan"])
    if any(_blank(q) for q in data["open_questions"]):
        errors.append("Open questions must be non-empty text.")
    return errors


def _number(value):
    return (not isinstance(value, bool) and isinstance(value, (int, float))
            and math.isfinite(value) and value >= 0)


def validate_blueprint(bp, agent_ids):
    if not isinstance(bp, dict):
        return ["'blueprint' must be an object."]
    errors = [f"Blueprint: '{k}' is missing." for k in ("bottleneck", "path_reason", "next_step")
              if _blank(bp.get(k))]
    if bp.get("best_path") not in PATHS:
        errors.append(f"Blueprint: 'best_path' must be one of {', '.join(PATHS)}.")
    if bp.get("first_agent") is not None and bp["first_agent"] not in agent_ids:
        errors.append(f"Blueprint: unknown first AI agent '{bp['first_agent']}'.")
    fixes = bp.get("fixes")
    if not isinstance(fixes, list) or not 3 <= len(fixes) <= 8:
        errors.append("Blueprint: list 3 to 8 fixes, in order.")
        fixes = []
    for n, f in enumerate(fixes, 1):
        for key in ("fix", "solves", "who", "when"):
            if not isinstance(f, dict) or _blank(f.get(key)):
                errors.append(f"Blueprint fix {n}: '{key}' is missing.")
    for key, fields in (("pain_points", ("said", "causes", "where")), ("needs_from_client", None)):
        items = bp.get(key)
        if not isinstance(items, list) or not items:
            errors.append(f"Blueprint: '{key}' needs at least one item.")
        elif any(_blank(i) if fields is None else not isinstance(i, dict) or any(_blank(i.get(f)) for f in fields)
                 for i in items):
            errors.append(f"Blueprint: every item in '{key}' must be complete.")
    tools = bp.get("tools")
    if not isinstance(tools, list):
        errors.append("Blueprint: 'tools' must be a list.")
        tools = []
    for n, t in enumerate(tools, 1):
        if not isinstance(t, dict):
            errors.append(f"Blueprint tool {n}: must be an object.")
            continue
        for key in ("name", "used_for", "why"):
            if _blank(t.get(key)):
                errors.append(f"Blueprint tool {n}: '{key}' is missing.")
        if t.get("decision") not in TOOL_DECISIONS:
            errors.append(f"Blueprint tool {n}: 'decision' must be keep, connect or cancel.")
        if t.get("monthly_cost") is not None and not _number(t["monthly_cost"]):
            errors.append(f"Blueprint tool {n}: 'monthly_cost' must be a number, or null if unknown.")
    return errors


def validate_marketing(plan):
    if not isinstance(plan, dict):
        return ["'marketing_plan' must be an object."]
    errors = [f"Marketing plan: '{k}' is missing." for k in ("big_idea", "agreed_result")
              if _blank(plan.get(k))]
    shapes = {"doors": ("name", "goal", "why", "track", "rules"), "partner_tiers": ("tier", "who", "contact"),
              "months": ("goal",), "ad_messages": ("audience", "channel", "message"),
              "budget": ("item", "amount", "starts"), "sources": ("text", "url")}
    for key, fields in shapes.items():
        items = plan.get(key)
        if not isinstance(items, list) or any(
                not isinstance(i, dict) or any(_blank(i.get(f)) for f in fields) for i in items):
            errors.append(f"Marketing plan: '{key}' must be a list of complete items.")
    if errors:
        return errors
    if not 2 <= len(plan["doors"]) <= 6:
        errors.append("Marketing plan: use 2 to 6 doors.")
    if len(plan["months"]) != 3:
        errors.append("Marketing plan: use exactly 3 months.")
    if not plan["budget"]:
        errors.append("Marketing plan: 'budget' needs at least one item.")

    def complete(items, fields):
        return isinstance(items, list) and items and not any(
            not isinstance(i, dict) or any(_blank(i.get(f)) for f in fields) for i in items)
    for d in plan["doors"]:
        if not complete(d.get("actions"), ("when", "do", "who")):
            errors.append(f"Marketing door '{d['name']}': every action needs when, do and who.")
    names, planned = {d["name"] for d in plan["doors"]}, set()
    for n, m in enumerate(plan["months"], 1):
        if not complete(m.get("tasks"), ("door", "task")):
            errors.append(f"Marketing month {n}: every task needs a door and a task.")
            continue
        for t in m["tasks"]:
            planned.add(t["door"])
            if t["door"] not in names | {"All"}:
                errors.append(f"Marketing month {n}: unknown door '{t['door']}'.")
    errors += [f"Marketing door '{d}' is not in the 90-day plan." for d in sorted(names - planned)]
    ids = [s.get("id") for s in plan["sources"]]
    if len(ids) != len(set(map(str, ids))):
        errors.append("Marketing plan: source ids must be different.")
    if any(not s["url"].startswith("https://") for s in plan["sources"]):
        errors.append("Marketing plan: every source needs an https link.")
    text = plan["big_idea"] + " ".join(d["why"] for d in plan["doors"])
    for ref in sorted(set(re.findall(r"\[(\d+)\]", text))):
        if ref not in map(str, ids):
            errors.append(f"Marketing plan: source [{ref}] is not listed.")
    return errors


def hours_per_week(task):
    """Hours only when both numbers were supplied. Never a guess."""
    times, mins = task.get("times_per_week"), task.get("minutes_each")
    return None if times is None or mins is None else times * mins / 60


# ------------------------------------------------------------------- drawing
class Page:
    def __init__(self, name):
        self.name, self.boxes, self.edges, self.logo = name, [], [], None

    def box(self, x, y, w, h, paras, kind="plain", size=12, align="left",
            shape="rect", valign="middle", color="#1A1A1A", link=None):
        """paras is a list of (text, bold) paragraphs."""
        self.boxes.append(dict(id=f"b{len(self.boxes) + 1}", x=x, y=y, w=w, h=h,
                               paras=paras, kind=kind, size=size, align=align,
                               shape=shape, valign=valign, color=color, link=link))
        return self.boxes[-1]

    def edge(self, a, b, a_at, b_at, via=(), label="", dashed=False):
        """a_at and b_at are (x, y) fractions of the box where the arrow joins."""
        self.edges.append(dict(a=a, b=b, a_at=a_at, b_at=b_at, via=list(via),
                               label=label, dashed=dashed))

    def size(self):
        return (max(b["x"] + b["w"] for b in self.boxes) + 40,
                max(b["y"] + b["h"] for b in self.boxes) + 40)


def wrap(paras, w, size, inset=20):
    out = []
    for text, bold in paras:
        chars = max(8, int((w - inset) / (size * (0.58 if bold else 0.54))))
        out += [(line, bold) for line in (textwrap.wrap(text, chars) or [""])]
    return out


def height(paras, w, size=12, inset=20, extra=18):
    return math.ceil(len(wrap(paras, w, size, inset)) * size * 1.3 + extra)


def add_logo(page, right):
    """Put the logo at the top right. right is the x where the content ends."""
    if brand.LOGO_SMALL.exists():
        page.logo = (right - 220, 22, 220, 220 / brand.LOGO_RATIO)


def header(page, data, subtitle):
    page.box(40, 20, 1100, 34, [(f"{data['client']}: {page.name}", True)], "none", 22)
    page.box(40, 56, 1100, 24, [(subtitle, False)], "none", 13, color="#555555")


def blueprint_page(data):
    page, bp = Page("Blueprint"), data["blueprint"]
    header(page, data, "What to fix, in what order, and who should do it")
    first = next((a for a in data["ai_agents"] if a["id"] == bp.get("first_agent")), None)
    agent = ([("First AI agent: " + first["name"], True), ("Replaces: " + first["replaces"], False)]
             if first else [("First AI agent", True), ("None needed yet", False)])
    cards = [("stuck", [("Biggest bottleneck", True), (bp["bottleneck"], False)]), ("ai", agent),
             ("trigger", [("Best path: " + bp["best_path"], True), (bp["path_reason"], False)])]
    h = max(height(paras, 405, 13) for _, paras in cards)
    for i, (kind, paras) in enumerate(cards):
        page.box(40 + i * 420, 100, 405, h, paras, kind, 13)
    rows = [([str(n), f["fix"], f["solves"], f["who"], f["when"]],
             ["trigger" if n <= 3 else "lane", "plain", "plain", "human", "plain"])
            for n, f in enumerate(bp["fixes"], 1)]
    y = table(page, 40, 124 + h, [50, 420, 375, 250, 150],
              ["#", "What to fix, in order", "Problem it solves", "Who does it", "When"], rows)
    color = {"keep": "trigger", "connect": "ai", "cancel": "stuck"}
    if bp["tools"]:
        rows = [([t["name"], t["used_for"],
                  "To confirm" if t.get("monthly_cost") is None else f"${t['monthly_cost']:,.0f}",
                  TOOL_DECISIONS[t["decision"]], t["why"]],
                 ["plain", "plain", "plain", color[t["decision"]], "plain"]) for t in bp["tools"]]
        y = table(page, 40, y + 28, [250, 270, 140, 120, 465],
                  ["Tool", "Used for", "Cost a month", "Decision", "Why"], rows)
    paras = [("Next step: " + bp["next_step"], True)]
    h = height(paras, 1245, 13)
    page.box(40, y + 24, 1245, h, paras, "lane", 13)
    page.box(40, y + 36 + h, 1245, 40, [(brand.COMMUNITY_TEXT, True)], "ai", 14, "center",
             color=brand.LINK, link=brand.COMMUNITY_URL)
    add_logo(page, 1285)
    return page


def journey_page(data):
    page = Page("Customer Journey")
    header(page, data, f"{data['service']}, from first contact to delivery")
    names = {a["id"]: a["name"] for a in data["ai_agents"]}
    for i, (kind, label) in enumerate((("human", "Team does it"), ("system", "System automation"),
                                       ("ai", "AI agent does it"))):
        page.box(40 + i * 170, 86, 160, 24, [(label, False)], kind, 11, "center")

    def action_paras(n, a):
        doer = names[a["agent"]] if a["by"] == "ai" else DOERS[a["by"]]
        return [(f"{n}. {a['text']}", False), (doer, True)]

    cols = []
    for n, s in enumerate(data["stages"], 1):
        cols.append(dict(
            stage=[(f"{n}. {s['name']}", True), (s["goal"], False), (f"Owner: {s['owner']}", False)],
            trigger=[(t, False) for t in s["triggers"]],
            actions=[(a["by"], action_paras(i, a)) for i, a in enumerate(s["actions"], 1)],
            exit=[(s["moves_on_when"], False)],
            stuck=[(s["if_stuck"], False)],
            kpi=[(f"{k['name']}: {k['target']}", False) for k in s["kpis"]]))

    gap = 22
    def actions_h(c):
        return sum(height(p, COL_W) + gap for _, p in c["actions"]) - gap
    rows = [
        ("stage", "Stage", max(height(c["stage"], COL_W, 13) for c in cols)),
        ("trigger", "Triggers", max(height(c["trigger"], COL_W) for c in cols)),
        ("actions", "Actions, in order", max(actions_h(c) for c in cols)),
        ("exit", "Moves on when", max(height(c["exit"], COL_W, inset=60, extra=26) for c in cols)),
        ("stuck", "If it stalls", max(height(c["stuck"], COL_W) for c in cols)),
        ("kpi", "KPIs", max(height(c["kpi"], COL_W) for c in cols)),
    ]
    y, tops, heights = TOP, {}, {}
    total = LANE_W + len(cols) * (COL_W + GUTTER) + PAD
    add_logo(page, 40 + total)
    for key, label, h in rows:
        page.box(40, y, total, h + 2 * PAD, [("", False)], "plain")
        page.box(40, y, LANE_W, h + 2 * PAD, [(label, True)], "lane", 13, "center")
        tops[key], heights[key] = y + PAD, h
        y += h + 2 * PAD

    placed = []
    for i, c in enumerate(cols):
        x = 40 + LANE_W + GUTTER + i * (COL_W + GUTTER)
        stage = page.box(x, tops["stage"], COL_W, heights["stage"], c["stage"], "stage", 13,
                         "center", color="#FFFFFF")
        trig = page.box(x, tops["trigger"], COL_W, heights["trigger"], c["trigger"], "trigger")
        cards, ay = [], tops["actions"]
        for by, paras in c["actions"]:
            h = height(paras, COL_W)
            cards.append(page.box(x, ay, COL_W, h, paras, by))
            ay += h + gap
        done = page.box(x, tops["exit"], COL_W, heights["exit"], c["exit"], "exit", 12,
                        "center", "hexagon")
        stuck = page.box(x, tops["stuck"], COL_W, heights["stuck"], c["stuck"], "stuck")
        page.box(x, tops["kpi"], COL_W, heights["kpi"], c["kpi"], "kpi")
        chain = [stage, trig, *cards, done]
        for a, b in zip(chain, chain[1:]):
            page.edge(a, b, (0.5, 1), (0.5, 0))
        page.edge(done, stuck, (0.5, 1), (0.5, 0), label="Not yet", dashed=True)
        back = x - 16
        page.edge(stuck, cards[0], (0, 0.5), (0, 0.5), dashed=True,
                  via=[(back, stuck["y"] + stuck["h"] / 2), (back, cards[0]["y"] + cards[0]["h"] / 2)])
        placed.append((stage, done))
    for (_, done), (nxt, _) in zip(placed, placed[1:]):
        mid = done["x"] + COL_W + 36
        page.edge(done, nxt, (1, 0.5), (0, 0.5), label="Yes",
                  via=[(mid, done["y"] + done["h"] / 2), (mid, nxt["y"] + nxt["h"] / 2)])
    return page


def agents_page(data):
    page = Page("AI Agents")
    header(page, data, "Which agent takes over which repeating work, and when it hands off to a person")
    stage_names = {}
    for s in data["stages"]:
        for a in s["actions"]:
            if a["by"] == "ai":
                stage_names.setdefault(a["agent"], [])
                if s["name"] not in stage_names[a["agent"]]:
                    stage_names[a["agent"]].append(s["name"])
    w = 400
    for i, (area, label) in enumerate(AREAS.items()):
        x, y = 40 + i * (w + 30), 100
        page.box(x, y, w, 36, [(label, True)], "stage", 15, "center", color="#FFFFFF")
        y += 50
        for a in (a for a in data["ai_agents"] if a["area"] == area):
            used = ", ".join(stage_names.get(a["id"], [])) or "Across all stages"
            paras = [(a["name"], True), (f"Replaces: {a['replaces']}", False),
                     (f"Starts when: {a['trigger']}", False), (f"Does: {a['does']}", False),
                     (f"Hands off when: {a['hands_off_when']}", False),
                     (f"Never: {a['never_does']}", False), (f"Stages: {used}", False)]
            h = height(paras, w, extra=24)
            page.box(x, y, w, h, paras, "ai")
            y += h + 16
    return page


def autopilot_page(data):
    page = Page("Autopilot Plan")
    header(page, data, "How many AI agents the business needs, the order to build them, and what people still do")
    agents, tasks = data["ai_agents"], data["repeating_tasks"]
    by_area = ", ".join(f"{sum(a['area'] == k for a in agents)} {label}" for k, label in AREAS.items())
    count = {v: sum(t["verdict"] == v for t in tasks) for v in VERDICTS}
    boxes = [("exit", f"AI agents needed: {len(agents)}", by_area),
             ("ai", f"Repeating tasks AI runs: {count['replace']} of {len(tasks)}", "A person handles exceptions"),
             ("trigger", f"Tasks AI drafts: {count['assist']} of {len(tasks)}", "A person approves every time"),
             ("human", f"Tasks people keep: {count['human']} of {len(tasks)}", "Not suitable for AI today")]
    for i, (kind, big, small) in enumerate(boxes):
        page.box(40 + i * 315, 100, 300, 76, [(big, True), (small, False)], kind, 13, "center")
    rows = []
    for a in sorted(agents, key=lambda a: a["build_phase"]):
        does = "; ".join(t["task"] for t in tasks if t.get("agent") == a["id"])
        rows.append(([PHASES[a["build_phase"]], a["name"], AREAS[a["area"]], does, a["needs"]],
                     ["lane", "ai", "plain", "plain", "plain"]))
    y = table(page, 40, 200, [130, 190, 150, 385, 390],
              ["Order", "AI agent", "Area", "Repeating work it covers", "Must be ready first"], rows)
    stays = [f"{s['name']}: {a['text']}" for s in data["stages"] for a in s["actions"] if a["by"] == "human"]
    if stays:
        table(page, 40, y + 30, [1245], ["What people still do"], [([t], ["human"]) for t in stays])
    return page


DOOR_KINDS = ("ai", "trigger", "human", "stuck", "system", "kpi")


def marketing_page(data):
    page, plan = Page("90-Day Marketing Plan"), data["marketing_plan"]
    header(page, data, plan["big_idea"] + ".")
    kinds = {d["name"]: DOOR_KINDS[i] for i, d in enumerate(plan["doors"])}
    n = len(plan["doors"])
    w = (1245 - 15 * (n - 1)) / n
    cards = [[(f"{i}. {d['name']}", True), (d["goal"], False), (f"Track: {d['track']}", False)]
             for i, d in enumerate(plan["doors"], 1)]
    h = max(height(c, w) for c in cards)
    for i, (d, c) in enumerate(zip(plan["doors"], cards)):
        page.box(40 + i * (w + 15), 100, w, h, c, kinds[d["name"]])
    top, bottom = 100 + h + 30, 0
    heads = []
    for i, m in enumerate(plan["months"]):
        x, y = 40 + i * 435, top
        heads.append(page.box(x, y, 375, 54, [(f"Month {i + 1}", True), (m["goal"], False)], "stage", 14,
                              "center", color="#FFFFFF"))
        y += 68
        for t in m["tasks"]:
            paras = [(t["door"], True), (t["task"], False)]
            th = height(paras, 375)
            page.box(x, y, 375, th, paras, kinds.get(t["door"], "plain"))
            y += th + 10
        bottom = max(bottom, y)
    for a, b in zip(heads, heads[1:]):
        page.edge(a, b, (1, 0.5), (0, 0.5))
    y = table(page, 40, bottom + 16, [520, 475, 250], ["Budget", "Amount", "Starts"],
              [([b["item"], b["amount"], b["starts"]], ["plain"] * 3) for b in plan["budget"]])
    paras = [("Agreed result: " + plan["agreed_result"], True)]
    page.box(40, y + 16, 1245, height(paras, 1245, 13), paras, "lane", 13)
    return page


def table(page, x, y, widths, head, rows):
    """rows is a list of (cells, kinds)."""
    cx = x
    for w, text in zip(widths, head):
        page.box(cx, y, w, 32, [(text, True)], "stage", 12, color="#FFFFFF")
        cx += w
    y += 32
    for cells, kinds in rows:
        h = max(height([(c, False)], w) for c, w in zip(cells, widths))
        cx = x
        for c, w, kind in zip(cells, widths, kinds):
            page.box(cx, y, w, h, [(c, False)], kind)
            cx += w
        y += h
    return y


def tasks_page(data):
    page = Page("Repeating Tasks")
    header(page, data, "Work done again and again, and whether AI should take it over")
    names = {a["id"]: a["name"] for a in data["ai_agents"]}
    color = {"replace": "ai", "assist": "trigger", "human": "human"}
    rows, saved, unknown = [], 0, 0
    for t in data["repeating_tasks"]:
        hrs = hours_per_week(t)
        if t["verdict"] == "replace":
            saved, unknown = saved + (hrs or 0), unknown + (hrs is None)
        rows.append(([t["task"], AREAS[t["area"]], "Ask client" if hrs is None else f"{hrs:.1f}",
                      VERDICTS[t["verdict"]], names.get(t.get("agent"), "None"), t.get("why") or ""],
                     ["plain", "plain", "plain", color[t["verdict"]], "plain", "plain"]))
    y = table(page, 40, 100, [280, 140, 110, 120, 190, 400],
              ["Task", "Area", "Hours a week", "Decision", "AI agent", "Why"], rows)
    note = f"Current hours a week on tasks AI would replace: {saved:.1f}."
    if unknown:
        note += f" {unknown} more replaceable task(s) have no time estimate yet."
    page.box(40, y + 16, 1240, 34, [(note, True)], "lane", 13)
    return page


def kpi_page(data):
    page = Page("KPIs and Questions")
    header(page, data, "What to measure at each stage, and what the client still needs to confirm")
    rows = [([s["name"], k["name"], k["formula"], k["source"], k["target"]], ["plain"] * 5)
            for s in data["stages"] for k in s["kpis"]]
    y = table(page, 40, 100, [190, 230, 400, 220, 200],
              ["Stage", "KPI", "How it is calculated", "Where the data comes from", "Target"], rows)
    if data["open_questions"]:
        table(page, 40, y + 30, [1240], ["Open questions for the client"],
              [([f"{i}. {q}"], ["trigger"]) for i, q in enumerate(data["open_questions"], 1)])
    return page


def pages(data):
    first = [blueprint_page(data)] if "blueprint" in data else []
    plan = [marketing_page(data)] if "marketing_plan" in data else []
    return first + [journey_page(data)] + plan + [autopilot_page(data), agents_page(data), tasks_page(data),
                    kpi_page(data)]


# -------------------------------------------------------------------- output
def to_drawio(page_list):
    root = ET.Element("mxfile", host="app.diagrams.net", type="device")
    for p_no, page in enumerate(page_list, 1):
        w, h = page.size()
        diagram = ET.SubElement(root, "diagram", id=f"page{p_no}", name=page.name)
        model = ET.SubElement(diagram, "mxGraphModel", grid="1", gridSize="10", guides="1",
                              connect="1", arrows="1", page="1", pageScale="1", math="0",
                              pageWidth=str(math.ceil(w)), pageHeight=str(math.ceil(h)))
        cells = ET.SubElement(model, "root")
        ET.SubElement(cells, "mxCell", id="0")
        ET.SubElement(cells, "mxCell", id="1", parent="0")
        for b in page.boxes:
            fill, stroke = COLORS[b["kind"]]
            style = (f"whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};"
                     f"fontColor={b['color']};fontSize={b['size']};align={b['align']};"
                     f"verticalAlign={b['valign']};spacingLeft=6;spacingRight=6;")
            if b["shape"] == "hexagon":
                style = "shape=hexagon;perimeter=hexagonPerimeter2;fixedSize=1;size=18;" + style
            elif b["kind"] not in ("plain", "lane", "none"):
                style = "rounded=1;arcSize=6;" + style
            value = "<br>".join(f"<b>{escape(t)}</b>" if bold else escape(t)
                                for t, bold in b["paras"])
            if b["link"]:
                holder = ET.SubElement(cells, "UserObject", id=b["id"], label=value, link=b["link"])
                cell = ET.SubElement(holder, "mxCell", style=style, vertex="1", parent="1")
            else:
                cell = ET.SubElement(cells, "mxCell", id=b["id"], value=value, style=style,
                                     vertex="1", parent="1")
            ET.SubElement(cell, "mxGeometry", {"x": str(b["x"]), "y": str(b["y"]),
                          "width": str(b["w"]), "height": str(b["h"]), "as": "geometry"})
        if page.logo:
            x, y, w, h = page.logo
            cell = ET.SubElement(cells, "mxCell", id="logo", vertex="1", parent="1",
                                 style="shape=image;imageAspect=1;aspect=fixed;image=data:image/png,"
                                       + brand.logo_data() + ";")
            ET.SubElement(cell, "mxGeometry", {"x": str(x), "y": str(y), "width": str(w),
                          "height": f"{h:.1f}", "as": "geometry"})
        for n, e in enumerate(page.edges, 1):
            style = ("edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=block;endFill=1;"
                     f"strokeColor={brand.ARROW};fontSize=11;exitX={e['a_at'][0]};exitY={e['a_at'][1]};"
                     f"entryX={e['b_at'][0]};entryY={e['b_at'][1]};exitPerimeter=0;entryPerimeter=0;"
                     f"dashed={int(e['dashed'])};")
            cell = ET.SubElement(cells, "mxCell", id=f"e{n}", value=escape(e["label"]), style=style,
                                 edge="1", parent="1", source=e["a"]["id"], target=e["b"]["id"])
            geo = ET.SubElement(cell, "mxGeometry", {"relative": "1", "as": "geometry"})
            if e["via"]:
                arr = ET.SubElement(geo, "Array", {"as": "points"})
                for x, y in e["via"]:
                    ET.SubElement(arr, "mxPoint", x=str(x), y=str(y))
    ET.indent(root)
    return ET.tostring(root, encoding="unicode", xml_declaration=True)


def to_svg(page_list):
    """All pages stacked in one picture, for a quick look without draw.io."""
    body, offset, width = [], 0, 0
    for page in page_list:
        w, h = page.size()
        width = max(width, w)
        body.append(f'<g transform="translate(0 {offset})">')
        if page.logo:
            body.append('<image x="%s" y="%s" width="%s" height="%.1f" ' % page.logo
                        + f'href="data:image/png;base64,{brand.logo_data()}"/>')
        for b in page.boxes:
            fill, stroke = COLORS[b["kind"]]
            x, y, bw, bh = b["x"], b["y"], b["w"], b["h"]
            if b["shape"] == "hexagon":
                pts = [(x + 18, y), (x + bw - 18, y), (x + bw, y + bh / 2),
                       (x + bw - 18, y + bh), (x + 18, y + bh), (x, y + bh / 2)]
                body.append('<polygon points="%s" fill="%s" stroke="%s"/>' % (
                    " ".join(f"{px},{py}" for px, py in pts), fill, stroke))
            else:
                radius = 0 if b["kind"] in ("plain", "lane", "none") else 5
                body.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="{radius}" '
                            f'fill="{fill}" stroke="{stroke}"/>')
            size = b["size"]
            lines = wrap(b["paras"], bw, size, 60 if b["shape"] == "hexagon" else 20)
            ty = y + (bh - len(lines) * size * 1.3) / 2 + size
            tx, anchor = (x + bw / 2, "middle") if b["align"] == "center" else (x + 9, "start")
            for text, bold in lines:
                body.append(f'<text x="{tx}" y="{ty:.1f}" font-size="{size}" fill="{b["color"]}" '
                            f'text-anchor="{anchor}" font-weight="{"bold" if bold else "normal"}">'
                            f'{escape(text)}</text>')
                ty += size * 1.3
        for e in page.edges:
            def at(box, frac):
                return box["x"] + box["w"] * frac[0], box["y"] + box["h"] * frac[1]
            pts = [at(e["a"], e["a_at"]), *e["via"], at(e["b"], e["b_at"])]
            dash = ' stroke-dasharray="5 4"' if e["dashed"] else ""
            body.append('<polyline points="%s" fill="none" stroke="#444B54"%s marker-end="url(#a)"/>'
                        % (" ".join(f"{px},{py}" for px, py in pts), dash))
            if e["label"]:
                k = (len(pts) - 1) // 2
                lx, ly = ((pts[k][i] + pts[k + 1][i]) / 2 for i in (0, 1))
                body.append(f'<text x="{lx + 4}" y="{ly + 4}" font-size="11">{escape(e["label"])}</text>')
        body.append("</g>")
        offset += h + 30
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{offset}" '
            f'viewBox="0 0 {width} {offset}" font-family="Helvetica, Arial, sans-serif">'
            '<defs><marker id="a" markerWidth="9" markerHeight="8" refX="8" refY="4" orient="auto">'
            '<path d="M0 0L9 4L0 8z" fill="#444B54"/></marker></defs>'
            '<rect width="100%" height="100%" fill="#fff"/>' + "\n".join(body) + "</svg>")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Draw a customer journey for draw.io.")
    parser.add_argument("journey", type=Path)
    parser.add_argument("--check", action="store_true", help="validate only, draw nothing")
    args = parser.parse_args(argv)
    try:
        data = json.loads(args.journey.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        print(f"Could not read {args.journey}: {err}", file=sys.stderr)
        return 1
    errors = validate(data)
    if errors:
        print("Fix these before drawing:", *(f"- {e}" for e in errors), sep="\n", file=sys.stderr)
        return 1
    if args.check:
        print("Journey data is valid.")
        return 0
    drawn = pages(data)
    for name, text in (("customer-journey.drawio", to_drawio(drawn)),
                       ("customer-journey-preview.svg", to_svg(drawn))):
        out = args.journey.parent / name
        out.write_text(text, encoding="utf-8")
        print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
