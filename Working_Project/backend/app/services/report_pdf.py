"""Professional PDF report built with ReportLab from a stored analysis."""
import io
import re
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.graphics.charts.barcharts import HorizontalBarChart, VerticalBarChart
from reportlab.graphics.charts.linecharts import HorizontalLineChart
from reportlab.graphics.shapes import Circle, Drawing, Rect, String, Wedge
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import BaseDocTemplate, Frame, KeepTogether, NextPageTemplate, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.platypus.tableofcontents import TableOfContents

FONTS = Path(__file__).resolve().parents[1] / "assets"
pdfmetrics.registerFont(TTFont("Body", str(FONTS / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("Body-Bold", str(FONTS / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-Bold", italic="Body", boldItalic="Body-Bold")

INK, MUTED, LINE, ACC, SOFT = colors.HexColor("#111827"), colors.HexColor("#5b6475"), colors.HexColor("#e2e5ee"), colors.HexColor("#4f46e5"), colors.HexColor("#f4f4fd")
SW = {"strengths": ("#e3f6e8", "#1d7a3c"), "weaknesses": ("#fdf5d3", "#8a6100"), "opportunities": ("#e2edfd", "#1f55b0"), "threats": ("#fde6e6", "#b02a2a")}
W = A4[0] - 40 * mm

st = lambda n, **k: ParagraphStyle(n, fontName=k.pop("font", "Body"), **k)
H1 = st("H1", font="Body-Bold", fontSize=15, leading=20, textColor=INK, spaceBefore=16, spaceAfter=7, keepWithNext=1)
H2 = st("H2", font="Body-Bold", fontSize=10.5, leading=14, textColor=ACC, spaceBefore=9, spaceAfter=4, keepWithNext=1)
P = st("P", fontSize=9, leading=13.6, textColor=INK, spaceAfter=5)
S = st("S", fontSize=7.6, leading=10.6, textColor=MUTED, spaceAfter=4)
C = st("C", fontSize=8, leading=11, textColor=INK)
CB = st("CB", font="Body-Bold", fontSize=8, leading=11, textColor=INK)
CH = st("CH", font="Body-Bold", fontSize=8, leading=11, textColor=colors.white)
B = st("B", fontSize=9, leading=13.2, textColor=INK, leftIndent=11, bulletIndent=1, spaceAfter=3)


def x(t):
    return escape(re.sub(r"\s+", " ", str(t if t is not None else "-")))


def para(t, s=P):
    return Paragraph(x(t), s)


def bullets(items):
    out = []
    for i in items:
        t = i["text"] if isinstance(i, dict) else i
        src = f' <font size="6.8" color="#5b6475">[{x(i["source"])}]</font>' if isinstance(i, dict) and i.get("source") else ""
        out.append(Paragraph(x(t) + src, B, bulletText="•"))
    return out


def table(head, rows, widths):
    t = Table([[Paragraph(x(h), CH) for h in head]] + [[c if not isinstance(c, (str, int, float)) and c is not None else Paragraph(x(c), C) for c in r] for r in rows],
              colWidths=[w * W for w in widths], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), ACC), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 1), (-1, -1), .5, LINE),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#fafbfe")]), ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    return t


def score_color(v):
    return colors.HexColor("#1d9a55" if v >= 60 else "#d99a06" if v >= 45 else "#d23f3f")


def gauge(score, band, size=150, bg=colors.white):
    d = Drawing(size, size * .66)
    cx, cy, r = size / 2, 12, size / 2 - 6
    d.add(Wedge(cx, cy, r, 0, 180, fillColor=LINE, strokeColor=None))
    d.add(Wedge(cx, cy, r, 180 - 1.8 * score, 180, fillColor=score_color(score), strokeColor=None))
    d.add(Circle(cx, cy, r * .68, fillColor=bg, strokeColor=None))
    d.add(Rect(0, 0, size, cy, fillColor=bg, strokeColor=None))
    d.add(String(cx, cy + 14, f"{score:g}", fontName="Body-Bold", fontSize=22, textAnchor="middle", fillColor=INK))
    d.add(String(cx, cy + 1, f"out of 100, {band}", fontName="Body", fontSize=7.5, textAnchor="middle", fillColor=MUTED))
    return d


def hbars(pairs, width=W, color=ACC, vmax=100, fmt="%g", by_score=False):
    pairs = pairs[::-1]
    h = 20 * len(pairs) + 24
    d = Drawing(width, h)
    c = HorizontalBarChart()
    c.x, c.y, c.width, c.height = 135, 16, width - 175, h - 22
    c.data = [[v for _, v in pairs]]
    c.categoryAxis.categoryNames = [n for n, _ in pairs]
    c.categoryAxis.labels.fontName, c.categoryAxis.labels.fontSize = "Body", 7.8
    c.categoryAxis.strokeColor = LINE
    c.categoryAxis.visibleTicks = 0
    c.valueAxis.valueMin, c.valueAxis.valueMax = 0, vmax
    c.valueAxis.labels.fontName, c.valueAxis.labels.fontSize = "Body", 7
    c.valueAxis.strokeColor, c.valueAxis.gridStrokeColor, c.valueAxis.visibleGrid = None, LINE, 1
    c.bars[0].fillColor, c.bars[0].strokeColor = color, None
    if by_score:
        for i, (_, v) in enumerate(pairs):
            c.bars[(0, i)].fillColor = score_color(v)
    c.barWidth, c.groupSpacing = 9, 7
    c.barLabelFormat, c.barLabels.fontName, c.barLabels.fontSize, c.barLabels.nudge = fmt, "Body", 7.5, 11
    d.add(c)
    return d


def vbars(names, vals, width=W, height=135):
    d = Drawing(width, height)
    c = VerticalBarChart()
    c.x, c.y, c.width, c.height = 28, 20, width - 36, height - 30
    c.data = [vals]
    c.categoryAxis.categoryNames = [str(n) for n in names]
    for a in (c.categoryAxis, c.valueAxis):
        a.labels.fontName, a.labels.fontSize = "Body", 7
    c.valueAxis.valueMin = 0
    c.valueAxis.strokeColor, c.valueAxis.gridStrokeColor, c.valueAxis.visibleGrid = None, LINE, 1
    c.categoryAxis.strokeColor = LINE
    c.categoryAxis.visibleTicks = 0
    c.bars[0].fillColor, c.bars[0].strokeColor = ACC, None
    d.add(c)
    return d


def line(names, vals, width=W, height=130):
    d = Drawing(width, height)
    c = HorizontalLineChart()
    c.x, c.y, c.width, c.height = 48, 20, width - 58, height - 30
    c.data = [vals]
    c.categoryAxis.categoryNames = [str(n) for n in names]
    for a in (c.categoryAxis, c.valueAxis):
        a.labels.fontName, a.labels.fontSize = "Body", 7
    c.valueAxis.strokeColor, c.valueAxis.gridStrokeColor, c.valueAxis.visibleGrid = None, LINE, 1
    c.categoryAxis.strokeColor = LINE
    c.lines[0].strokeColor, c.lines[0].strokeWidth = ACC, 1.8
    d.add(c)
    return d


class Doc(BaseDocTemplate):
    def __init__(self, buf, title):
        super().__init__(buf, pagesize=A4, title=f"{title} - startup analysis report", author="AI Startup Intelligence")
        full = Frame(20 * mm, 18 * mm, W, A4[1] - 40 * mm, 0, 0, 0, 0)
        self.report_title = title
        self.addPageTemplates([PageTemplate("cover", [full], onPage=self._cover), PageTemplate("body", [full], onPage=self._page)])

    def _cover(self, c, _):
        c.setFillColor(ACC); c.rect(0, A4[1] - 9 * mm, A4[0], 9 * mm, stroke=0, fill=1)

    def _page(self, c, _):
        c.setFont("Body", 7.4); c.setFillColor(MUTED)
        c.drawString(20 * mm, A4[1] - 13 * mm, f"{self.report_title[:70]}  |  Startup analysis report")
        c.drawRightString(A4[0] - 20 * mm, 10 * mm, f"Page {c.getPageNumber()}")
        c.drawString(20 * mm, 10 * mm, "AI Startup Intelligence. Decision support only, not financial or legal advice.")
        c.setStrokeColor(LINE); c.line(20 * mm, A4[1] - 15 * mm, A4[0] - 20 * mm, A4[1] - 15 * mm)

    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name == "H1":
            key = f"h{self.seq.nextf('h')}"
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(f.getPlainText(), key)
            self.notify("TOCEntry", (0, f.getPlainText(), self.page, key))


def money(v, cur):
    if v is None:
        return "-"
    sym = {"INR": "₹", "USD": "$", "EUR": "€", "GBP": "£"}.get(cur, cur + " ")
    if cur == "INR":
        return f"{sym}{v / 1e7:,.2f} crore" if abs(v) >= 1e7 else f"{sym}{v / 1e5:,.2f} lakh" if abs(v) >= 1e5 else f"{sym}{v:,.0f}"
    return f"{sym}{v / 1e9:,.2f}bn" if abs(v) >= 1e9 else f"{sym}{v / 1e6:,.2f}m" if abs(v) >= 1e6 else f"{sym}{v:,.0f}"


def build(a: dict, created: datetime) -> bytes:
    n, sc, ind, nb, cp, p, prov = a["narrative"], a["score"], a["industry"], a["neighbourhood"], a["competitors"], a["profile"], a["provenance"]
    fin, ms = a["financials"], a["market_size"]
    cur = fin["currency"]
    k = [0]

    def h(t):
        k[0] += 1
        return Paragraph(f"{k[0]}. {x(t)}", H1)

    src = lambda key: para(f"Source of this text: {prov[key]['label']}.", S)
    F = [Spacer(1, 32 * mm), Paragraph("STARTUP ANALYSIS REPORT", st("k", font="Body-Bold", fontSize=9, leading=12, textColor=ACC, spaceAfter=8)),
         Paragraph(x(a["title"]), st("T", font="Body-Bold", fontSize=26, leading=32, textColor=INK, spaceAfter=8)),
         para(f"{ind['industry']} | {created:%d %B %Y}", st("sub", fontSize=10, leading=14, textColor=MUTED, spaceAfter=18)),
         Table([[gauge(sc["overall"], sc["band"], bg=SOFT), [para(n["bottom_line"], st("bl", font="Body-Bold", fontSize=11.5, leading=16, textColor=INK, spaceAfter=6)), para(sc["explanation"])]]],
               colWidths=[165, W - 165], style=[("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("BACKGROUND", (0, 0), (-1, -1), SOFT), ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 12), ("TOPPADDING", (0, 0), (-1, -1), 12), ("BOTTOMPADDING", (0, 0), (-1, -1), 12)]),
         Spacer(1, 12), Paragraph("How to read the sources", H2),
         *bullets(["Dataset: counted from the bundled public company directory or World Bank file.", "Your description and Your inputs: taken from what you entered.",
                   "Rule: judged by a fixed rule in the application.", "AI: written by a language model from the evidence above and checked for unsupported figures and names. Review it before relying on it."]),
         NextPageTemplate("body"), PageBreak()]
    toc = TableOfContents()
    toc.levelStyles = [st("toc", fontSize=9.5, leading=19, textColor=INK)]
    F += [Paragraph("Contents", st("ct", font="Body-Bold", fontSize=15, leading=20, textColor=INK, spaceAfter=8)), toc, PageBreak()]

    F += [h("Startup idea overview"), para(a["description"]), Paragraph("What the text analysis found", H2),
          table(["Element", "Finding"], [["Industry", f"{ind['industry']} ({'chosen by you' if a['industry_source'] == 'user' else 'predicted from the text'})"], ["Problem", " ".join(p["problem"]) or "Not stated"], ["Solution", " ".join(p["solution"]) or "Not stated"],
                                         ["Differentiator", " ".join(p["differentiator"]) or "Not stated"], ["Customers", ", ".join(s["name"] for s in p["segments"]) or "Not stated"], ["Revenue model", ", ".join(p["revenue_models"]) or "Not stated"],
                                         ["Technologies", ", ".join(p["technologies"]) or "Not stated"], ["Key terms", ", ".join(t["term"] for t in p["keyphrases"][:8])], ["Plan completeness", f"{p['completeness']}%"]], [.24, .76]), Spacer(1, 10)]
    F += [h("Executive summary"), para(n["summary"]), para(n["bottom_line"], st("PB", font="Body-Bold", fontSize=9, leading=13.6, textColor=INK, spaceAfter=5)), src("summary")]
    F += [h("Market intelligence"), *bullets(n["market_insights"]), src("market_insights"),
          KeepTogether([Paragraph(f"New {ind['industry']} companies per year in the dataset", H2), vbars([t["year"] for t in ind["trend"]], [t["companies"] for t in ind["trend"]])])]
    if ms.get("tam"):
        r = [[lab, f"{ms[z]['customers']:,}", money(ms[z]["value"], cur)] if ms.get(z) else [lab, "Insufficient information", "-"] for z, lab in (("tam", "Total market (TAM)"), ("sam", "Serviceable market (SAM)"), ("som", "Obtainable market (SOM)"))]
        base = f"your count of {int(ms['inputs']['target_count']):,} target customers" if ms["inputs"].get("target_count") else f"{ms['country']} population of {ms.get('population', 0):,} in {ms.get('population_year')} (World Bank)"
        F += [KeepTogether([Paragraph("Market size from your assumptions", H2), table(["Level", "Customers", "Value per year"], r, [.4, .3, .3]), Spacer(1, 4), para(f"Based on {base} and the percentages and price you entered. It is a calculation, not a forecast.", S)])]
    else:
        F += [Paragraph("Market size from your assumptions", H2), para("Insufficient information. Enter a customer count or a share of the population on the Market intelligence page.")]
    if a.get("macro") and a["macro"].get("gdp_usd"):
        m = a["macro"]
        F += [KeepTogether([Paragraph(f"Economic background: {m['country']}", H2), para(f"Population {m['population']:,} ({m['population_year']}). GDP per person ${m['gdp_per_capita']:,} ({m['gdp_year']}). Average yearly GDP growth over five years {m['gdp_cagr5']}%, in current US dollars. Source: World Bank."),
                            line([t["year"] for t in m["series"]], [t["gdp_bn"] for t in m["series"]]), para("GDP in billions of current US dollars.", S)])]
    F += [h("Industry trends")]
    if a["rising"]:
        F += [table(["Theme", "New companies 2024-2026", "Share 2024-2026", "Share 2021-2023", "Change"], [[t["tag"], t["recent"], f"{t['recent_share']}%", f"{t['previous_share']}%", f"{t['lift']}x"] for t in a["rising"]], [.32, .2, .17, .17, .14]), Spacer(1, 4),
              para("Share of the industry's new companies that carry the theme. The change is smoothed so that small counts do not dominate. It shows founder activity, not revenue.", S)]
    F += [h("Target customers"), *bullets(n["customer_needs"])]
    F += [h("Customer segmentation"), table(["Segment", "Type", "Priority", "Similar companies serving it", "Typical needs"], [[s["name"], s["type"], s["priority"], f"{s['similar_companies']} ({s['coverage']}%)", ", ".join(s["needs"])] for s in a["segments"]] or [["No segment found", "", "", "", ""]], [.23, .09, .14, .2, .34])]
    if a["niches"]["clusters"]:
        F += [Paragraph("Niches among similar companies", H2), table(["Niche", "Companies", "Still active", "Examples"], [[c["label"], c["companies"], f"{c['active_rate']}%", ", ".join(c["examples"])] for c in a["niches"]["clusters"]], [.34, .14, .14, .38])]
    F += [h("Competitor analysis"), para(f"{cp['direct']} operating or acquired companies and {cp['inactive']} inactive ones were matched by text similarity. Public company descriptions are the only source, so features, prices and local competitors may be missing."),
          table(["Company", "What it does", "Status", "Team", "Match", "Pricing"], [[Paragraph(x(c["name"]), CB), c["one_liner"], f"{c['status']}, {c['batch']}", c["team_size"], f"{c['similarity']:g}%", c["pricing"] or "Not in dataset"] for c in cp["items"]], [.17, .34, .17, .08, .1, .14]),
          Paragraph("Strengths and weaknesses", H2), table(["Company", "Strengths", "Weaknesses"], [[Paragraph(x(c["name"]), CB), "; ".join(c["strengths"]), "; ".join(c["weaknesses"])] for c in cp["items"][:6]], [.2, .4, .4])]
    if cp["gap"]:
        F += [Paragraph("Content gap", H2), para("Your key terms and how many of the closest operating companies mention them."), table(["Term", "Mentioned by", "Gap"], [[g["term"], f"{g['covered_by']} of {g['of']}", "Yes" if g["gap"] else "No"] for g in cp["gap"][:10]], [.5, .3, .2])]
    F += [h("SWOT analysis")]
    cell = lambda key: [Paragraph(key.title(), st(key, font="Body-Bold", fontSize=9.5, leading=13, textColor=colors.HexColor(SW[key][1]), spaceAfter=3))] + [Paragraph(x(i["text"]), st("sw", fontSize=8, leading=11.4, textColor=INK, leftIndent=9, spaceAfter=3), bulletText="•") for i in a["swot"][key]]
    g = Table([[cell("strengths"), cell("weaknesses")], [cell("opportunities"), cell("threats")]], colWidths=[W / 2] * 2)
    g.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, 0), SW["strengths"][0]), ("BACKGROUND", (1, 0), (1, 0), SW["weaknesses"][0]), ("BACKGROUND", (0, 1), (0, 1), SW["opportunities"][0]), ("BACKGROUND", (1, 1), (1, 1), SW["threats"][0]),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("INNERGRID", (0, 0), (-1, -1), 4, colors.white), ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9), ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    F += [g, Spacer(1, 5), src("swot")]
    F += [h("Feasibility assessment"), para(sc["explanation"]), hbars([(q["label"], q["score"]) for q in sc["parameters"]], by_score=True)]
    F += [table(["Parameter and weight", "Component", "Score", "Reason"], [[Paragraph(f"{x(q['label'])}<br/><font size='7' color='#5b6475'>{q['score']:g}, weight {q['weight'] * 100:.0f}%</font>", CB) if i == 0 else "", c["name"], "-" if c["value"] is None else f"{100 * c['value']:.0f}", c["reason"]] for q in sc["parameters"] for i, c in enumerate(q["components"])], [.21, .23, .08, .48])]
    F += [h("Financial considerations")]
    i = fin["inputs"]
    F += [table(["Item", "Value"], [["Starting budget", money(i["budget"], cur)], ["Monthly cost", money(i["monthly_cost"], cur)], ["Monthly price", money(i["price_monthly"], cur)], ["Customers expected in year one", f"{int(i['customers_year1']):,}" if i["customers_year1"] else "-"],
                                    ["Runway without income", f"{fin['runway_months']} months" if fin["runway_months"] else "-"], ["Customers needed to break even", f"{int(fin['break_even_customers']):,}" if fin["break_even_customers"] else "-"]], [.5, .5]), Spacer(1, 5)]
    if fin["projection"]:
        F += [KeepTogether([Paragraph("Cash balance over 12 months", H2), line([f"M{t['month']}" for t in fin["projection"]], [t["cash"] for t in fin["projection"]]), para(fin["assumption"], S)])]
    else:
        F += [para("Not provided: " + ", ".join(fin["missing"]) + ". Add these on the Feasibility page for a 12-month cash view.")]
    F += [h("Risk assessment"), table(["Risk", "Level", "Why", "What to do"], [[Paragraph(x(r["name"]), CB), r["level"], r["why"], r["action"]] for r in a["risks"]], [.18, .1, .39, .33])]
    F += [h("Business model suggestions"), table(["Model", "Fit", "Description", "Why"], [[Paragraph(x(m["name"]), CB), f"{m['fit']}%", m["description"], m["why"]] for m in a["business_models"]], [.22, .08, .36, .34]),
          Paragraph("Business model canvas", H2), table(["Block", "Starting point"], [[b["block"], "; ".join(b["items"])] for b in a["canvas"]], [.28, .72])]
    F += [h("Recommendations"), *bullets(n["recommendations"]), src("recommendations"), Paragraph("Action plan", H2), table(["When", "Step", "Detail"], [[s["when"], Paragraph(x(s["title"]), CB), s["detail"]] for s in a["action_plan"]], [.15, .27, .58])]
    F += [KeepTogether([h("Final feasibility score"), Table([[gauge(sc["overall"], sc["band"]), [para(f"Final score: {sc['overall']:g} out of 100 ({sc['band']}).", st("fs", font="Body-Bold", fontSize=11, leading=15, textColor=INK, spaceAfter=5)),
          para(f"{sc['coverage']}% of the scoring inputs were available. Bands: 75 and above strong, 60 to 74 promising, 45 to 59 needs work, below 45 high risk. The weights are design choices and the score has not been shown to predict business success.")]]], colWidths=[165, W - 165], style=[("VALIGN", (0, 0), (-1, -1), "MIDDLE")])])]
    F += [h("Data sources"), *bullets([f"Company data: public Y Combinator directory through the yc-oss/api mirror, snapshot of {a['data_meta']['snapshot_date']}, {a['data_meta']['companies']:,} companies. It covers one accelerator and leans towards the United States and technology.",
          f"Economic data: World Bank GDP and population series up to {a['data_meta']['macro_last_year']} through github.com/datasets.",
          "Not covered: market revenue figures, private financials and most local competitors. Check these before making decisions."])]
    buf = io.BytesIO()
    Doc(buf, a["title"]).multiBuild(F)
    return buf.getvalue()
