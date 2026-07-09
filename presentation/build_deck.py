"""Build the presentation deck: 'Proximity-Based Outlier Detection'.

Warm Editorial theme (Georgia titles + Segoe UI body, terracotta/amber accents
on cream). Generates a self-contained .pptx with custom warm-styled visuals,
a native family-tree diagram, a comparison table, emoji cards, fade slide
transitions and (when ANIMATE=True) fade-in entrance animations.

Run:  python build_deck.py
"""

import itertools
import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

import make_figures

# --- toggle: entrance animations (transitions are always on) ----------------
ANIMATE = True

# --------------------------------------------------------------------------- #
# Palette (Warm Editorial)
# --------------------------------------------------------------------------- #
CREAM = RGBColor(0xFD, 0xF7, 0xF0)
INK = RGBColor(0x34, 0x30, 0x2C)
SUBTLE = RGBColor(0x8A, 0x7E, 0x73)
TERRA = RGBColor(0xE0, 0x7A, 0x5F)
TERRA_DK = RGBColor(0xC1, 0x53, 0x38)
AMBER = RGBColor(0xE9, 0xB4, 0x4C)
AMBER_DK = RGBColor(0xB9, 0x86, 0x2A)
SAGE = RGBColor(0x55, 0x70, 0x55)
RED = RGBColor(0xCE, 0x42, 0x4C)
BROWN = RGBColor(0x6D, 0x4C, 0x3D)
CARD = RGBColor(0xFF, 0xFF, 0xFF)
CARD2 = RGBColor(0xFB, 0xEE, 0xE2)
LIGHT_AMBER = RGBColor(0xF7, 0xE7, 0xC8)
LIGHT_TERRA = RGBColor(0xF7, 0xDD, 0xD2)
LINE = RGBColor(0xCF, 0xC2, 0xB4)

TITLE_FONT = "Georgia"
BODY = "Segoe UI"
EMOJI = "Segoe UI Emoji"

MARGIN = 0.9
CW = 11.53  # content width

ASSETS = os.path.join(os.path.dirname(__file__), "assets")
OUT = os.path.join(os.path.dirname(__file__),
                   "Proximity-Based-Outlier-Detection.pptx")


# --------------------------------------------------------------------------- #
# Low-level helpers
# --------------------------------------------------------------------------- #
def set_run(run, text, size, color, font=BODY, bold=False, italic=False):
    run.text = text
    f = run.font
    f.size = Pt(size)
    f.color.rgb = color
    f.name = font
    f.bold = bold
    f.italic = italic


def textbox(slide, l, t, w, h):
    tb = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tb.text_frame.word_wrap = True
    return tb, tb.text_frame


def no_shadow(shape):
    shape.shadow.inherit = False
    return shape


def rect(slide, l, t, w, h, color, line_color=None):
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(l), Inches(t),
                               Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = color
    if line_color is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line_color
    return no_shadow(s)


def oval(slide, l, t, d, color):
    s = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(l), Inches(t),
                               Inches(d), Inches(d))
    s.fill.solid()
    s.fill.fore_color.rgb = color
    s.line.fill.background()
    return no_shadow(s)


def blank(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = CREAM
    return s


def header(slide, kicker, title):
    _, tf = textbox(slide, MARGIN, 0.52, CW, 0.4)
    set_run(tf.paragraphs[0].add_run(), kicker.upper(), 13, AMBER_DK, BODY, True)
    _, tf2 = textbox(slide, MARGIN, 0.9, CW, 0.95)
    set_run(tf2.paragraphs[0].add_run(), title, 33, TERRA_DK, TITLE_FONT, True)
    rect(slide, MARGIN, 1.74, 0.85, 0.06, TERRA)


def footer(slide, n):
    rect(slide, MARGIN, 7.02, CW, 0.014, LINE)
    _, tf = textbox(slide, MARGIN, 7.06, 8, 0.3)
    set_run(tf.paragraphs[0].add_run(),
            "Proximity-Based Outlier Detection", 10, SUBTLE)
    _, tf2 = textbox(slide, MARGIN + CW - 1.4, 7.06, 1.4, 0.3)
    tf2.paragraphs[0].alignment = PP_ALIGN.RIGHT
    set_run(tf2.paragraphs[0].add_run(), f"{n:02d}", 10, SUBTLE)


def bullets(slide, items, l, t, w, h, size=18, gap=12):
    tb, tf = textbox(slide, l, t, w, h)
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        p.line_spacing = 1.08
        rm = p.add_run()
        set_run(rm, "●  ", size - 4, AMBER, BODY, True)
        if isinstance(item, tuple):
            head, desc = item
            set_run(p.add_run(), head + " ", size, TERRA_DK, BODY, True)
            if desc:
                set_run(p.add_run(), desc, size, INK, BODY)
        else:
            set_run(p.add_run(), item, size, INK, BODY)
    return tb


def picture(slide, path, l, t, w, region_h=None):
    p = slide.shapes.add_picture(path, Inches(l), Inches(t), width=Inches(w))
    if region_h is not None:
        p.top = Emu(int(Inches(t) + (Inches(region_h) - p.height) / 2))
    return p


def card(slide, l, t, w, h, emoji, head, body, accent):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(l), Inches(t),
                               Inches(w), Inches(h))
    s.adjustments[0] = 0.09
    s.fill.solid()
    s.fill.fore_color.rgb = CARD
    s.line.color.rgb = accent
    s.line.width = Pt(1.5)
    no_shadow(s)
    tf = s.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = tf.margin_right = Inches(0.16)
    tf.margin_top = Inches(0.16)
    set_run(tf.paragraphs[0].add_run(), emoji, 28, INK, EMOJI)
    p1 = tf.add_paragraph()
    p1.space_before = Pt(4)
    set_run(p1.add_run(), head, 15, TERRA_DK, BODY, True)
    p2 = tf.add_paragraph()
    p2.space_before = Pt(2)
    p2.line_spacing = 1.05
    set_run(p2.add_run(), body, 12, INK, BODY)
    return s


def box(slide, l, t, w, h, text, fill, txt, size=14, line_color=None):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(l), Inches(t),
                               Inches(w), Inches(h))
    s.adjustments[0] = 0.14
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line_color is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line_color
        s.line.width = Pt(1.5)
    no_shadow(s)
    tf = s.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    set_run(p.add_run(), text, size, txt, BODY, True)
    return s


def connect(slide, x1, y1, x2, y2):
    cn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1),
                                    Inches(y1), Inches(x2), Inches(y2))
    cn.line.color.rgb = LINE
    cn.line.width = Pt(1.75)
    return no_shadow(cn)


def caption(slide, text, l, t, w, size=12, color=SUBTLE, align=PP_ALIGN.CENTER):
    _, tf = textbox(slide, l, t, w, 0.4)
    tf.paragraphs[0].alignment = align
    set_run(tf.paragraphs[0].add_run(), text, size, color, BODY, italic=True)


# --------------------------------------------------------------------------- #
# Animation + transition (OOXML injection)
# --------------------------------------------------------------------------- #
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"


def add_fade_transition(slide, speed="med"):
    sld = slide._element
    for ex in sld.findall(qn("p:transition")):
        sld.remove(ex)
    tr = parse_xml(
        f'<p:transition xmlns:p="{P_NS}" spd="{speed}"><p:fade/></p:transition>')
    clr = sld.find(qn("p:clrMapOvr"))
    (clr if clr is not None else sld.find(qn("p:cSld"))).addnext(tr)


def _click_par(spid, ids, grp):
    a, b, c, d, e = ids
    return f'''<p:par><p:cTn id="{a}" fill="hold">
      <p:stCondLst><p:cond delay="indefinite"/></p:stCondLst>
      <p:childTnLst><p:par><p:cTn id="{b}" fill="hold">
        <p:stCondLst><p:cond delay="0"/></p:stCondLst>
        <p:childTnLst><p:par>
          <p:cTn id="{c}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" grpId="{grp}" nodeType="clickEffect">
            <p:stCondLst><p:cond delay="0"/></p:stCondLst>
            <p:childTnLst>
              <p:set><p:cBhvr>
                <p:cTn id="{d}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>
                <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>
                <p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>
              </p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>
              <p:animEffect transition="in" filter="fade"><p:cBhvr>
                <p:cTn id="{e}" dur="400"/>
                <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>
              </p:cBhvr></p:animEffect>
            </p:childTnLst>
          </p:cTn>
        </p:par></p:childTnLst>
      </p:cTn></p:par></p:childTnLst>
    </p:cTn></p:par>'''


def animate_fade_in(slide, shapes):
    shapes = [s for s in shapes if s is not None]
    if not shapes:
        return
    idc = itertools.count(3)
    pars = "".join(_click_par(s.shape_id, [next(idc) for _ in range(5)], g)
                   for g, s in enumerate(shapes))
    timing = parse_xml(
        f'<p:timing xmlns:p="{P_NS}"><p:tnLst><p:par>'
        f'<p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot">'
        f'<p:childTnLst><p:seq concurrent="1" nextAc="seek">'
        f'<p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
        f'{pars}</p:childTnLst></p:cTn>'
        f'<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
        f'<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>'
        f'</p:seq></p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>')
    sld = slide._element
    for ex in sld.findall(qn("p:timing")):
        sld.remove(ex)
    sld.append(timing)


def finish(slide, n, targets, transition=True):
    if n:
        footer(slide, n)
    if transition:
        add_fade_transition(slide)
    if ANIMATE:
        animate_fade_in(slide, targets)


# --------------------------------------------------------------------------- #
# Slides
# --------------------------------------------------------------------------- #
def slide_title(prs, fig):
    s = blank(prs)
    oval(s, 9.7, -1.8, 4.2, LIGHT_AMBER)
    oval(s, -1.6, 4.6, 3.6, LIGHT_TERRA)
    _, tf = textbox(s, MARGIN, 1.5, CW, 0.4)
    set_run(tf.paragraphs[0].add_run(),
            "ADVANCED DATA MINING", 14, AMBER_DK, BODY, True)
    _, tf2 = textbox(s, MARGIN, 1.95, CW, 1.7)
    set_run(tf2.paragraphs[0].add_run(),
            "Proximity-Based\nOutlier Detection", 46, TERRA_DK, TITLE_FONT, True)
    _, tf3 = textbox(s, MARGIN, 3.75, CW, 0.6)
    set_run(tf3.paragraphs[0].add_run(),
            "Finding the points that don't belong", 22, BROWN, BODY,
            italic=True)
    motif = picture(s, fig["title_motif"], MARGIN, 4.55, 8.5)
    _, tf4 = textbox(s, MARGIN, 6.35, CW, 0.8)
    set_run(tf4.paragraphs[0].add_run(), "Renold Stephen", 16, INK, BODY, True)
    p = tf4.add_paragraph()
    set_run(p.add_run(),
            "Advanced Data Mining  ·  Christ University", 13, SUBTLE, BODY)
    finish(s, None, [motif])


def slide_what(prs, fig):
    s = blank(prs)
    header(s, "The basics", "What is an outlier?")
    img = picture(s, fig["intro"], 7.05, 2.0, 5.3, region_h=4.6)
    bl = bullets(s, [
        ("A point that doesn't fit the pattern —",
         "as if it came from a different process."),
        ("Everyday examples:",
         "a fraud payment, a broken sensor, a 300 mph taxi ride."),
        ("Rare by nature —", "usually a tiny slice of the data."),
        ("The goal:", "flag them automatically, without labels."),
    ], MARGIN, 2.1, 5.9, 4.4, size=18)
    finish(s, 2, [img, bl])


def slide_why(prs, fig):
    s = blank(prs)
    header(s, "Motivation", "Why hunt for outliers?")
    data = [
        ("💳", "Fraud", "Unusual payments or transactions.", TERRA),
        ("🛰️", "Faulty sensors", "GPS glitches, broken readings.", AMBER),
        ("🛡️", "Cyber-security", "Intrusions differ from normal traffic.", SAGE),
        ("🩺", "Health alerts", "Abnormal vitals, early warnings.", RED),
    ]
    w, gap, t, h = 2.62, 0.35, 2.45, 2.55
    cards = []
    for i, (e, hd, bd, ac) in enumerate(data):
        cards.append(card(s, MARGIN + i * (w + gap), t, w, h, e, hd, bd, ac))
    _, tf = textbox(s, MARGIN, 5.4, CW, 0.6)
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER
    set_run(tf.paragraphs[0].add_run(),
            "…and cleaning messy data before any analysis begins.",
            16, BROWN, BODY, italic=True)
    finish(s, 3, cards)


def slide_core(prs, fig):
    s = blank(prs)
    header(s, "The core idea", "You are known by the company you keep")
    img = picture(s, fig["neighbours"], 7.0, 2.0, 5.4, region_h=4.6)
    bl = bullets(s, [
        ("Proximity means closeness —", "how near a point is to the others."),
        ("Normal points", "sit close to many neighbours."),
        ("Outliers", "sit far away, with few near neighbours."),
        ("Unsupervised:", "the geometry alone reveals them — no labels."),
    ], MARGIN, 2.1, 5.85, 4.4, size=18)
    finish(s, 4, [img, bl])


def slide_family(prs, fig):
    s = blank(prs)
    header(s, "The landscape", "Two ways to measure proximity")
    # Row 1: root
    box(s, 5.17, 2.0, 3.0, 0.7, "Outlier Detection", BROWN, CARD, 15)
    # Row 2: four approaches
    labels = ["Statistical", "Proximity-based", "Clustering", "Reconstruction"]
    w2, gap2, y2 = 2.6, 0.376, 3.25
    xs = [MARGIN + i * (w2 + gap2) for i in range(4)]
    for i, lab in enumerate(labels):
        connect(s, 6.67, 2.7, xs[i] + w2 / 2, y2)
        if lab == "Proximity-based":
            box(s, xs[i], y2, w2, 0.72, lab, TERRA, CARD, 14)
        else:
            box(s, xs[i], y2, w2, 0.72, lab, CARD2, SUBTLE, 13)
    prox_cx = xs[1] + w2 / 2
    # Row 3: two branches under Proximity-based
    y3 = 4.75
    dcx, ecx = prox_cx - 1.5, prox_cx + 1.5
    connect(s, prox_cx, y2 + 0.72, dcx, y3)
    connect(s, prox_cx, y2 + 0.72, ecx, y3)
    b1 = box(s, dcx - 1.3, y3, 2.6, 0.72, "Distance-based", CARD, TERRA_DK, 14, TERRA)
    b2 = box(s, ecx - 1.3, y3, 2.6, 0.72, "Density-based", CARD, AMBER_DK, 14, AMBER)
    caption(s, "k-NN distance · DB(ε, π)", dcx - 1.5, y3 + 0.78, 3.0)
    caption(s, "LOF (and its variants)", ecx - 1.5, y3 + 0.78, 3.0)
    caption(s, "We focus on the two proximity branches — simple distance, and local density.",
            MARGIN, 6.35, CW, 13, BROWN)
    finish(s, 5, [b1, b2])


def slide_distance(prs, fig):
    s = blank(prs)
    header(s, "Approach 1 · Distance-based", "The lonely-point test")
    img = picture(s, fig["knn"], 6.95, 2.0, 5.5, region_h=4.6)
    bl = bullets(s, [
        ("k-NN distance:", "how far is your k-th nearest neighbour? Far = odd."),
        ("Radius test, DB(ε, π):", "too few neighbours within radius ε? Flag it."),
        ("Then just rank everyone", "and take the most distant few."),
        ("Simple, fast, intuitive —", "best when the crowd is evenly spread."),
    ], MARGIN, 2.1, 5.8, 4.4, size=17)
    finish(s, 6, [img, bl])


def slide_catch(prs, fig):
    s = blank(prs)
    header(s, "The catch", "When 'far' isn't the whole story")
    img = picture(s, fig["varying"], 6.95, 2.0, 5.5, region_h=4.6)
    bl = bullets(s, [
        ("Real data has dense and sparse regions.", ""),
        ("A point can be close in distance,",
         "yet clearly out of place beside a tight crowd."),
        ("One global cut-off misses it —",
         "and wrongly flags normal points in sparse areas."),
        ("So we need a local view of density.", ""),
    ], MARGIN, 2.1, 5.8, 4.4, size=17)
    finish(s, 7, [img, bl])


def slide_lof(prs, fig):
    s = blank(prs)
    header(s, "Approach 2 · Density-based", "LOF: compare your crowd to theirs")
    img = picture(s, fig["lof"], 6.95, 2.0, 5.5, region_h=4.6)
    bl = bullets(s, [
        ("Local Outlier Factor (LOF)",
         "asks: is my area emptier than my neighbours'?"),
        ("LOF ≈ 1", "you fit right in — normal."),
        ("LOF ≫ 1", "far emptier than your neighbours — a local outlier."),
        ("Its superpower:", "catching outliers hiding next to dense clusters."),
    ], MARGIN, 2.1, 5.8, 4.4, size=17)
    finish(s, 8, [img, bl])


def slide_table(prs, fig):
    s = blank(prs)
    header(s, "At a glance", "Distance vs Density")
    rows = [
        ("", "Distance-based", "Density-based"),
        ("In one line", "How far are my nearest neighbours?",
         "Is my area emptier than my neighbours'?"),
        ("Best when", "Density is fairly even", "Density varies across the data"),
        ("Superpower", "Simple, fast, intuitive", "Finds local outliers others miss"),
        ("Watch out", "One global cut-off is coarse", "A bit more to compute & tune"),
        ("Example", "k-NN distance · DB(ε, π)", "LOF · COF · LOCI · LoOP"),
    ]
    gf = s.shapes.add_table(len(rows), 3, Inches(MARGIN), Inches(2.05),
                            Inches(CW), Inches(4.1))
    tbl = gf.table
    tbl.first_row = False
    tbl.horz_banding = False
    tbl.columns[0].width = Inches(2.3)
    tbl.columns[1].width = Inches(4.615)
    tbl.columns[2].width = Inches(4.615)
    for r, (c0, c1, c2) in enumerate(rows):
        for c, text in enumerate((c0, c1, c2)):
            cell = tbl.cell(r, c)
            cell.margin_left = cell.margin_right = Inches(0.14)
            cell.margin_top = cell.margin_bottom = Inches(0.07)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            cell.text_frame.word_wrap = True
            if r == 0 and c == 1:
                cell.fill.solid(); cell.fill.fore_color.rgb = TERRA
                set_run(p.add_run(), text, 15, CARD, BODY, True)
            elif r == 0 and c == 2:
                cell.fill.solid(); cell.fill.fore_color.rgb = AMBER
                set_run(p.add_run(), text, 15, INK, BODY, True)
            elif c == 0:
                cell.fill.solid(); cell.fill.fore_color.rgb = CARD2
                set_run(p.add_run(), text, 13, TERRA_DK, BODY, True)
            else:
                cell.fill.solid(); cell.fill.fore_color.rgb = CARD
                set_run(p.add_run(), text, 13, INK, BODY)
    finish(s, 9, [gf])


def slide_remember(prs, fig):
    s = blank(prs)
    header(s, "Good to know", "Four things to remember")
    data = [
        ("📏", "Scale features", "Big-number features hijack distance otherwise.", TERRA),
        ("🎚️", "Pick k with care", "Small k = jumpy; large k = over-smoothed.", AMBER),
        ("🏷️", "No labels needed", "Unsupervised — great when fraud is unknown.", SAGE),
        ("🌌", "Mind dimensions", "In many dimensions, distances blur together.", RED),
    ]
    w, gap, t, h = 2.62, 0.35, 2.6, 2.7
    cards = []
    for i, (e, hd, bd, ac) in enumerate(data):
        cards.append(card(s, MARGIN + i * (w + gap), t, w, h, e, hd, bd, ac))
    finish(s, 10, cards)


def slide_takeaways(prs, fig):
    s = blank(prs)
    oval(s, 10.0, 4.4, 4.0, LIGHT_AMBER)
    header(s, "In a nutshell", "Key takeaways")
    bl = bullets(s, [
        ("Outliers don't belong —", "far from neighbours, or in empty regions."),
        ("Proximity is unsupervised —", "no labelled examples required."),
        ("Distance-based is simple & global —", "great when density is even."),
        ("Density-based (LOF) is local —",
         "it catches outliers hiding near dense clusters."),
        ("Remember:", "scale features, choose k, watch high dimensions."),
    ], MARGIN, 2.1, 8.4, 3.8, size=18)
    closing = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(MARGIN),
                                 Inches(5.75), Inches(CW), Inches(1.05))
    closing.adjustments[0] = 0.16
    closing.fill.solid(); closing.fill.fore_color.rgb = TERRA
    closing.line.fill.background(); no_shadow(closing)
    ctf = closing.text_frame
    ctf.vertical_anchor = MSO_ANCHOR.MIDDLE
    ctf.paragraphs[0].alignment = PP_ALIGN.CENTER
    set_run(ctf.paragraphs[0].add_run(),
            "Find the point that doesn't belong.    ", 20, CARD, TITLE_FONT, True)
    set_run(ctf.paragraphs[0].add_run(), "Thank you · Questions?", 18, CARD2, BODY)
    finish(s, 11, [bl, closing])


# --------------------------------------------------------------------------- #
def build():
    fig = make_figures.make_all()
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    for builder in [slide_title, slide_what, slide_why, slide_core,
                    slide_family, slide_distance, slide_catch, slide_lof,
                    slide_table, slide_remember, slide_takeaways]:
        builder(prs, fig)
    prs.save(OUT)
    print(f"Saved {OUT}  ({len(prs.slides)} slides, ANIMATE={ANIMATE})")


if __name__ == "__main__":
    build()
