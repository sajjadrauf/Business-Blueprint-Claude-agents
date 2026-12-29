#!/usr/bin/env python3
"""Turn a finished journey.json into the client's Blueprint PDF.

Usage:
    python3 scripts/build_pdf.py clients/<client>/journey.json
    python3 scripts/build_pdf.py clients/<client>/journey.json --diagram-link URL

Writes blueprint.pdf beside the JSON file, with a clickable draw.io link.
Without --diagram-link, the link carries the diagram inside itself: no upload
or draw.io account is needed, and it is a snapshot of this version. Needs
reportlab (pip install -r requirements.txt). Logo, colors and links are in
scripts/brand.py.
"""
import argparse
import base64
import json
import sys
import zlib
from html import escape
from pathlib import Path
from urllib.parse import quote, urlparse

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, Image, KeepTogether,
                                NextPageTemplate, PageBreak, PageTemplate, Paragraph, Spacer,
                                Table, TableStyle)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import brand  # noqa: E402
import build_drawio as bd  # noqa: E402

BLACK, INK, MUTED, LINE, LINK = (colors.HexColor(c) for c in
                                 (brand.BLACK, "#1A1A1A", "#5A6472", "#CBD0D6", brand.LINK))
MARGIN, WIDTH = 50, letter[0] - 100
MAP_SCALE = 0.6


def heading_font(name, fallback):
    """Poppins when it is in assets/fonts, otherwise the built-in font."""
    path = brand.FONTS / f"{name}.ttf"
    if not path.exists():
        return fallback
    pdfmetrics.registerFont(TTFont(name, str(path)))
    return name


BOLD = heading_font("Poppins-Bold", "Helvetica-Bold")
SEMI = heading_font("Poppins-SemiBold", "Helvetica-Bold")


def tint(kind):
    return colors.HexColor(bd.COLORS[kind][0])


def style(name, **kw):
    base = dict(fontName="Helvetica", fontSize=10.5, leading=14.5, textColor=INK)
    return ParagraphStyle(name, **{**base, **kw})


BODY = style("body", spaceAfter=6)
CELL = style("cell", fontSize=9, leading=11.8)
HEAD = style("head", fontName="Helvetica-Bold", fontSize=9, leading=11.8, textColor=colors.white)
H1 = style("h1", fontName=SEMI, fontSize=15.5, leading=20, textColor=BLACK,
           spaceBefore=18, spaceAfter=7, keepWithNext=1)
H2 = style("h2", fontName=SEMI, fontSize=11.5, leading=15, textColor=BLACK,
           spaceBefore=8, spaceAfter=4, keepWithNext=1)
BIG = style("big", fontName=BOLD, fontSize=28, leading=34, textColor=BLACK, spaceAfter=4)
NOTE = style("note", fontSize=9.5, leading=13, textColor=MUTED, spaceAfter=6)
BUTTON = style("button", fontName=SEMI, fontSize=12, leading=16,
               textColor=colors.white, alignment=TA_CENTER)


def diagram_link(xml, title):
    """A draw.io link that carries the diagram itself (draw.io's #R format)."""
    packer = zlib.compressobj(9, zlib.DEFLATED, -15)
    packed = packer.compress(quote(xml, safe="!~*'()").encode()) + packer.flush()
    return ("https://viewer.diagrams.net/?lightbox=1&edit=_blank&nav=1&page=1&title=" + quote(title, safe="")
            + "#R" + quote(base64.b64encode(packed).decode(), safe=""))


class Map(Flowable):
    """The customer journey page, drawn as sharp vector art."""

    def __init__(self, page):
        super().__init__()
        self.page = page
        w, h = page.size()
        self.width, self.height = w * MAP_SCALE, h * MAP_SCALE

    def wrap(self, *_):
        return self.width, self.height

    def draw(self):
        c, total = self.canv, self.page.size()[1]
        c.scale(MAP_SCALE, MAP_SCALE)
        if self.page.logo and brand.LOGO.exists():
            x, y, w, h = self.page.logo
            c.drawImage(str(brand.LOGO), x, total - y - h, w, h, mask="auto")
        for b in self.page.boxes:
            fill, stroke = bd.COLORS[b["kind"]]
            x, y, w, h = b["x"], total - b["y"] - b["h"], b["w"], b["h"]
            if fill != "none":
                c.setFillColor(colors.HexColor(fill))
                c.setStrokeColor(colors.HexColor(stroke))
                if b["shape"] == "hexagon":
                    p = c.beginPath()
                    p.moveTo(x + 18, y)
                    for px, py in ((x + w - 18, y), (x + w, y + h / 2), (x + w - 18, y + h),
                                   (x + 18, y + h), (x, y + h / 2)):
                        p.lineTo(px, py)
                    p.close()
                    c.drawPath(p, fill=1)
                elif b["kind"] in ("plain", "lane"):
                    c.rect(x, y, w, h, fill=1)
                else:
                    c.roundRect(x, y, w, h, 5, fill=1)
            lines = bd.wrap(b["paras"], w, b["size"], 60 if b["shape"] == "hexagon" else 20)
            ty = y + h - (h - len(lines) * b["size"] * 1.3) / 2 - b["size"]
            c.setFillColor(colors.HexColor(b["color"]))
            for text, bold in lines:
                c.setFont("Helvetica-Bold" if bold else "Helvetica", b["size"])
                if b["align"] == "center":
                    c.drawCentredString(x + w / 2, ty, text)
                else:
                    c.drawString(x + 9, ty, text)
                ty -= b["size"] * 1.3
        for e in self.page.edges:
            pts = [(b["x"] + b["w"] * at[0], total - b["y"] - b["h"] * at[1])
                   for b, at in ((e["a"], e["a_at"]), (e["b"], e["b_at"]))]
            pts[1:1] = [(px, total - py) for px, py in e["via"]]
            c.setStrokeColor(colors.HexColor("#444B54"))
            c.setDash([5, 4] if e["dashed"] else [])
            p = c.beginPath()
            p.moveTo(*pts[0])
            for pt in pts[1:]:
                p.lineTo(*pt)
            c.drawPath(p)
            c.setDash([])
            (ax, ay), (tx, ty) = pts[-2:]
            head = c.beginPath()
            head.moveTo(tx, ty)
            if abs(tx - ax) > abs(ty - ay):
                s = 8 if tx > ax else -8
                head.lineTo(tx - s, ty + 4)
                head.lineTo(tx - s, ty - 4)
            else:
                s = 8 if ty > ay else -8
                head.lineTo(tx - 4, ty - s)
                head.lineTo(tx + 4, ty - s)
            head.close()
            c.setFillColor(colors.HexColor("#444B54"))
            c.drawPath(head, fill=1, stroke=0)
            if e["label"]:
                k = (len(pts) - 1) // 2
                c.setFont("Helvetica", 11)
                c.drawString((pts[k][0] + pts[k + 1][0]) / 2 + 4,
                             (pts[k][1] + pts[k + 1][1]) / 2 - 4, e["label"])


def grid(head, rows, widths, tints=None):
    """tints maps (row, column) to a color kind. Rows count from 0."""
    data = [[Paragraph(escape(h), HEAD) for h in head]]
    data += [[Paragraph(escape(str(c)), CELL) for c in row] for row in rows]
    table = Table(data, colWidths=[w * WIDTH / sum(widths) for w in widths], repeatRows=1)
    rules = [("BACKGROUND", (0, 0), (-1, 0), BLACK), ("GRID", (0, 0), (-1, -1), 0.6, LINE),
             ("VALIGN", (0, 0), (-1, -1), "TOP"), ("NOSPLIT", (0, 0), (-1, 1)),
             ("TOPPADDING", (0, 0), (-1, -1), 3.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5)]
    for (r, c), kind in (tints or {}).items():
        rules.append(("BACKGROUND", (c, r + 1), (c, r + 1), tint(kind)))
    table.setStyle(TableStyle(rules))
    return table


def calendar(months, kinds):
    """Three months side by side, with each task colored by its door."""
    w = (WIDTH - 20) / 3
    columns = []
    for i, m in enumerate(months, 1):
        rows = [[Paragraph(f"<b>Month {i}</b><br/>{escape(m['goal'])}", style("m", fontSize=9.5, leading=12.5,
                                                                          textColor=colors.white))]]
        rules = [("BACKGROUND", (0, 0), (0, 0), BLACK), ("GRID", (0, 0), (-1, -1), 0.6, LINE),
                 ("TOPPADDING", (0, 0), (-1, -1), 3.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5)]
        for r, t in enumerate(m["tasks"], 1):
            rows.append([Paragraph(f"<b>{escape(t['door'])}</b><br/>{escape(t['task'])}", CELL)])
            rules.append(("BACKGROUND", (0, r), (0, r), tint(kinds.get(t["door"], "lane"))))
        table = Table(rows, colWidths=[w])
        table.setStyle(TableStyle(rules))
        columns.append(table)
    outer = Table([[columns[0], "", columns[1], "", columns[2]]], colWidths=[w, 10, w, 10, w])
    outer.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    return KeepTogether([outer, Spacer(1, 6)])


def card(rows, kind="lane", heading=None):
    """Label and value pairs in one box. The first pair is the title row."""
    title, *pairs = rows
    data = [[Paragraph(f"<b>{escape(title[0])}</b>", style("ct", fontSize=11, textColor=colors.white)),
             Paragraph(escape(title[1]), style("cr", fontSize=9, textColor=colors.white))]]
    data += [[Paragraph(f"<b>{escape(k)}</b>", CELL),
              Paragraph("<br/>".join(escape(v) for v in (value if isinstance(value, list) else [value])), CELL)]
             for k, value in pairs]
    table = Table(data, colWidths=[WIDTH * 0.27, WIDTH * 0.73])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BLACK), ("BACKGROUND", (0, 1), (0, -1), tint(kind)),
        ("BOX", (0, 0), (-1, -1), 0.6, LINE), ("LINEBELOW", (0, 1), (-1, -2), 0.4, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("VALIGN", (0, 0), (-1, 0), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    lead = [Paragraph(heading, H2)] if heading else []
    return KeepTogether([*lead, table, Spacer(1, 10)])


class Stripe(Flowable):
    """Thin bar in the three logo colors."""

    def wrap(self, *_):
        return WIDTH, 5

    def draw(self):
        for i, color in enumerate((brand.BLUE, brand.YELLOW, brand.GREEN)):
            self.canv.setFillColor(colors.HexColor(color))
            self.canv.rect(i * WIDTH / 3, 0, WIDTH / 3, 4, stroke=0, fill=1)


def button(link, text, color):
    label = Paragraph(f'<a href="{escape(link)}" color="white">{escape(text)}</a>',
                      BUTTON)
    table = Table([[label]], colWidths=[WIDTH])
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), color), ("TOPPADDING", (0, 0), (-1, -1), 8),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 11), ("ROUNDEDCORNERS", [6, 6, 6, 6])]))
    return table


def money(value):
    return "To confirm" if value is None else f"${value:,.0f}"


def story(data, link):
    bp, agents, tasks, stages = (data[k] for k in ("blueprint", "ai_agents", "repeating_tasks", "stages"))
    names = {a["id"]: a["name"] for a in agents}
    out, number = [], iter(range(1, 20))

    def section(title):
        out.append(Paragraph(f"{next(number)}. {title}", H1))

    if brand.LOGO.exists():
        w, h = ImageReader(str(brand.LOGO)).getSize()
        out.append(Image(str(brand.LOGO), width=36 * w / h, height=36, hAlign="LEFT"))
        out.append(Spacer(1, 12))
    out += [Stripe(), Spacer(1, 12), Paragraph("Your Blueprint", BIG),
            Paragraph(f"<b>{escape(data['client'])}</b><br/>{escape(data['service'])}", BODY),
            Paragraph(f"Prepared by {brand.NAME}. {escape(bp.get('prepared_on') or '')}", NOTE),
            Paragraph("This plan shows what to fix, in what order, and who should do it. "
                      "It is yours to keep, whether or not you hire us.", BODY),
            Spacer(1, 4), button(link, "Open the full customer journey in draw.io", BLACK),
            Paragraph("The button opens an online copy of the diagram. The full map is also on the last page.",
                      style("cap", fontSize=8.5, textColor=MUTED, spaceBefore=5, alignment=TA_CENTER))]

    section("The short version")
    first = next((a for a in agents if a["id"] == bp.get("first_agent")), None)
    short = [("Biggest bottleneck", bp["bottleneck"]),
             ("First three fixes", [f"{i}. {f['fix']}" for i, f in enumerate(bp["fixes"][:3], 1)]),
             ("First AI agent", f"{first['name']}. Replaces: {first['replaces'][0].lower() + first['replaces'][1:]}."
              if first else "None needed yet"),
             ("AI agents needed", f"{len(agents)} in total, built in order"),
             ("90-day marketing plan", " > ".join(m["goal"] for m in data["marketing_plan"]["months"])),
             ("Best path", f"{bp['best_path']}. {bp['path_reason']}.")]
    out.append(card([("At a glance", "")] + short))

    section("What is draining your business")
    out.append(grid(["What you told us", "What it causes", "Where it happens"],
                    [[p["said"], p["causes"], p["where"]] for p in bp["pain_points"]], [4, 3.5, 2.5]))

    section("What to fix, in order")
    out.append(grid(["#", "Fix", "Problem it solves", "Who does it", "When"],
                    [[i, f["fix"], f["solves"], f["who"], f["when"]] for i, f in enumerate(bp["fixes"], 1)],
                    [0.5, 3.6, 3, 2.2, 1.3], {(i, 0): "trigger" for i in range(3)}))

    section("Your customer journey")
    out.append(Paragraph("What happens at each stage, from the first contact to delivery.", BODY))
    for i, s in enumerate(stages, 1):
        acts = [f"{n}. {a['text']} ({names[a['agent']] if a['by'] == 'ai' else 'Your team' if a['by'] == 'human' else 'Automatic'})"
                for n, a in enumerate(s["actions"], 1)]
        out.append(card([(f"Stage {i}: {s['name']}", f"{s['goal']}. Owner: {s['owner']}"),
                         ("Starts when", s["triggers"]), ("What happens", acts),
                         ("Moves on when", s["moves_on_when"]), ("If it stalls", s["if_stuck"])]))

    plan = data["marketing_plan"]
    section("Your 90-day marketing action plan")
    out.append(Paragraph(escape(plan["big_idea"]) + ".", BODY))
    kinds = {d["name"]: bd.DOOR_KINDS[i] for i, d in enumerate(plan["doors"])}
    out.append(calendar(plan["months"], kinds))
    for i, d in enumerate(plan["doors"], 1):
        out.append(card([(f"Door {i}: {d['name']}", d["goal"]), ("Why it matters", d["why"]),
                         ("What to do", [f"{a['when']}: {a['do']} ({a['who']})" for a in d["actions"]]),
                         ("Track every month", d["track"]), ("Rules to follow", d["rules"])], kinds[d["name"]],
                        "Door by door" if i == 1 else None))
    if plan["partner_tiers"]:
        out += [Paragraph("How often to contact partners", H2),
                grid(["Tier", "Who", "Contact"], [[t["tier"], t["who"], t["contact"]] for t in plan["partner_tiers"]],
                     [1, 4, 5])]
    if plan["ad_messages"]:
        out += [Paragraph("What the ads say", H2),
                grid(["Audience", "Channel", "Message"],
                     [[a["audience"], a["channel"], a["message"]] for a in plan["ad_messages"]], [2, 2.5, 5.5])]
    out += [Paragraph("Marketing budget", H2),
            grid(["Item", "Amount, separate from our fee", "Starts"],
                 [[b["item"], b["amount"], b["starts"]] for b in plan["budget"]], [4.5, 4, 1.5]),
            Paragraph(f"<b>Agreed result:</b> {escape(plan['agreed_result'])}.", style("res", spaceBefore=6)),
            Paragraph("Advertising, referral and privacy rules differ by state and industry. Have a qualified "
                      "person check them before launch.", NOTE)]
    if plan["sources"]:
        out += [Paragraph(f'[{escape(str(s["id"]))}] {escape(s["text"])}. '
                          f'<a href="{escape(s["url"], quote=True)}" color="{brand.LINK}">Open source</a>',
                          style("src", fontSize=8.5, leading=11.5, textColor=MUTED)) for s in plan["sources"]]

    section("Your solution: what gets built")
    built = [[s["name"], "; ".join(s["triggers"]), a["text"]]
             for s in stages for a in s["actions"] if a["by"] == "system"]
    out.append(Paragraph("<b>One pipeline</b> with these stages: "
                         + escape(", ".join(s["name"] for s in stages)) + ".", BODY))
    if built:
        out.append(Paragraph("<b>Automations</b> that run on fixed rules, with no AI needed:", BODY))
        out.append(grid(["Stage", "Stage starts when", "What the system does"], built, [2, 3.6, 4.4]))

    section("Your AI agents")
    count = {v: sum(t["verdict"] == v for t in tasks) for v in bd.VERDICTS}
    if agents:
        out.append(Paragraph(f"You need <b>{len(agents)}</b>. Of {len(tasks)} repeating tasks, AI runs "
                             f"{count['replace']}, drafts {count['assist']} for a person to approve, and "
                             f"leaves {count['human']} to your people. "
                             "We test every agent, and none goes live until you approve it.", BODY))
    else:
        out.append(Paragraph("You do not need any AI agents yet.", BODY))
    for a in sorted(agents, key=lambda a: a["build_phase"]):
        out.append(card([(a["name"], f"{bd.AREAS[a['area']]}. {bd.PHASES[a['build_phase']][3:]}."),
                         ("Takes over", a["replaces"]), ("Starts when", a["trigger"]), ("What it does", a["does"]),
                         ("A person steps in", a["hands_off_when"]), ("It never does this", a["never_does"]),
                         ("Must be ready first", a["needs"])], "ai"))
    stays = [f"{s['name']}: {a['text']}" for s in stages for a in s["actions"] if a["by"] == "human"]
    if stays:
        out.append(Paragraph("What your people still do", H2))
        out += [Paragraph(escape(t), style("li", leftIndent=12, spaceAfter=2), bulletText="\u2022") for t in stays]

    if tasks:
        section("Time spent on repeating work")
        rows, tints, known, unknown = [], {}, 0, 0
        kinds = {"replace": "ai", "assist": "trigger", "human": "human"}
        for i, t in enumerate(tasks):
            hrs = bd.hours_per_week(t)
            if t["verdict"] == "replace":
                known, unknown = known + (hrs or 0), unknown + (hrs is None)
            rows.append([t["task"], "To confirm" if hrs is None else f"{hrs:.1f}",
                         bd.VERDICTS[t["verdict"]], names.get(t.get("agent"), "None")])
            tints[(i, 2)] = kinds[t["verdict"]]
        out.append(grid(["Task", "Hours a week today", "Decision", "AI agent"], rows, [4, 2, 1.8, 2.4], tints))
        text = f"Tasks AI would take over use about {known:.1f} hours a week today."
        if unknown:
            text += f" {unknown} more {'has' if unknown == 1 else 'have'} no time estimate yet."
        out.append(Paragraph(text, style("after", spaceBefore=6)))

    if bp["tools"]:
        section("Your tools")
        kinds = {"keep": "trigger", "connect": "ai", "cancel": "stuck"}
        out.append(grid(["Tool", "Used for", "Cost a month", "Decision", "Why"],
                        [[t["name"], t["used_for"], money(t.get("monthly_cost")),
                          bd.TOOL_DECISIONS[t["decision"]], t["why"]] for t in bp["tools"]],
                        [2.2, 2, 1.5, 1.2, 3.5], {(i, 3): kinds[t["decision"]] for i, t in enumerate(bp["tools"])}))
        saving = sum(t.get("monthly_cost") or 0 for t in bp["tools"] if t["decision"] == "cancel")
        if saving:
            out.append(Paragraph(f"Possible saving: {money(saving)} a month, once that work has moved "
                                 "and been tested.", style("after2", spaceBefore=6)))

    section("How we will know it works")
    out.append(grid(["Stage", "What we measure", "How it is calculated", "Data source", "Target"],
                    [[s["name"], k["name"], k["formula"], k["source"], k["target"]]
                     for s in stages for k in s["kpis"]], [1.8, 1.9, 3, 1.8, 1.5]))

    section("What we need from you")
    bullets = style("li2", leftIndent=12, spaceAfter=2)
    out += [Paragraph(escape(t), bullets, bulletText="\u2022") for t in bp["needs_from_client"]]
    if data["open_questions"]:
        out.append(Paragraph("Questions to answer", H2))
        out += [Paragraph(escape(q), style("li3", leftIndent=18, spaceAfter=3), bulletText=f"{i}.")
                for i, q in enumerate(data["open_questions"], 1)]

    section("Next step")
    out.append(Paragraph(escape(bp["next_step"]) + ".", BODY))
    out.append(KeepTogether([
        Spacer(1, 6), button(brand.COMMUNITY_URL, brand.COMMUNITY_TEXT, LINK),
        Paragraph('New here? Choose "Sign up" on the page.',
                  style("cap2", fontSize=8.5, textColor=MUTED, spaceBefore=5, alignment=TA_CENTER))]))
    out += [NextPageTemplate("map"), PageBreak(), Map(bd.journey_page(data))]
    return out


def build(data, link, target):
    w, h = bd.journey_page(data).size()
    size = (w * MAP_SCALE + 40, h * MAP_SCALE + 50)

    def footer(canvas, _doc):
        right = canvas._pagesize[0] - MARGIN
        font = ("Helvetica", 8.5)
        canvas.setFont(*font)
        page = f"Page {canvas.getPageNumber()}"
        link = urlparse(brand.COMMUNITY_URL).netloc
        link_right = right - canvas.stringWidth("Page 000", *font) - 14
        link_left = link_right - canvas.stringWidth(link, *font)
        title = f"Blueprint for {data['client']}"
        while canvas.stringWidth(title, *font) > link_left - MARGIN - 14:
            title = title.rstrip(".")[:-1].rstrip() + "..."
        canvas.setFillColor(MUTED)
        canvas.drawString(MARGIN, 26, title)
        canvas.drawRightString(right, 26, page)
        canvas.setFillColor(LINK)
        canvas.drawString(link_left, 26, link)
        canvas.linkURL(brand.COMMUNITY_URL, (link_left, 22, link_right, 36))

    doc = BaseDocTemplate(str(target), pagesize=letter, title=f"{data['client']}: Blueprint",
                          author=brand.NAME, subject="What to fix, in what order, and who should do it")
    doc.addPageTemplates([
        PageTemplate("doc", [Frame(MARGIN, 48, WIDTH, letter[1] - 96, 0, 0, 0, 0)], onPage=footer),
        PageTemplate("map", [Frame(20, 40, size[0] - 38, size[1] - 48, 0, 0, 0, 0)], onPage=footer,
                     pagesize=size)])
    doc.build(story(data, link))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build the client's Blueprint PDF.")
    parser.add_argument("journey", type=Path)
    parser.add_argument("--diagram-link", help="use this https link instead of the built-in one")
    args = parser.parse_args(argv)
    try:
        data = json.loads(args.journey.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        print(f"Could not read {args.journey}: {err}", file=sys.stderr)
        return 1
    errors = bd.validate(data)
    if not errors and "blueprint" not in data:
        errors = ["The 'blueprint' part is missing. Run blueprint-writer first."]
    if not errors and "marketing_plan" not in data:
        errors = ["The 'marketing_plan' part is missing. Run leadworx-planner first."]
    given = args.diagram_link
    if given and (urlparse(given).scheme != "https" or not urlparse(given).netloc):
        errors.append("--diagram-link must be a full https link.")
    odd = {c for c in json.dumps(data, ensure_ascii=False) if not c.encode("cp1252", "ignore")}
    if odd:
        errors.append("The PDF font cannot show these characters: " + " ".join(sorted(odd)))
    if errors:
        print("Fix these before making the PDF:", *(f"- {e}" for e in errors), sep="\n", file=sys.stderr)
        return 1
    link = given or diagram_link(bd.to_drawio(bd.pages(data)), f"{data['client']} journey")
    target = args.journey.parent / "blueprint.pdf"
    build(data, link, target)
    print(f"Wrote {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
