"""Build the presentation deck: 'Proximity-Based Outlier Detection'.

Academic content deck (definitions, formulas, citations) in a warm, light
editorial style (Georgia titles + Segoe UI body, terracotta/amber/green/brown
on cream — red reserved exclusively for 'outlier' in the figures). Morph
transitions between all slides; in-slide animated GIFs demonstrate each
algorithm live; entrance (fade-in) animations reveal bullets progressively.
Speaker notes are embedded on every slide.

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

ANIMATE = True

# --------------------------------------------------------------------------- #
# Palette — four clearly separated warm hues, plus red reserved for "outlier"
# --------------------------------------------------------------------------- #
CREAM = RGBColor(0xFD, 0xF7, 0xF0)
INK = RGBColor(0x3A, 0x32, 0x2C)
SUBTLE = RGBColor(0x8A, 0x7E, 0x73)
BROWN = RGBColor(0x5A, 0x3A, 0x2E)      # headings / structure
TERRA = RGBColor(0xE0, 0x7A, 0x4F)      # primary accent (kicker, distance-based)
AMBER = RGBColor(0xE3, 0xA1, 0x3A)      # secondary accent (density-based)
GREEN_D = RGBColor(0x3F, 0x6B, 0x44)    # tertiary accent ("normal" cue)
RED = RGBColor(0xC0, 0x39, 0x2B)        # reserved: outlier only (figures)
CARD = RGBColor(0xFF, 0xFF, 0xFF)
CARD2 = RGBColor(0xFB, 0xEE, 0xE2)
LIGHT_TERRA = RGBColor(0xF7, 0xDD, 0xD2)
LIGHT_AMBER = RGBColor(0xF7, 0xE7, 0xC8)
LINE = RGBColor(0xCF, 0xC2, 0xB4)

TITLE_FONT = "Georgia"
BODY = "Segoe UI"
EMOJI = "Segoe UI Emoji"

MARGIN = 0.9
CW = 11.53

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


def header(slide, kicker, title, title_size=30):
    _, tf = textbox(slide, MARGIN, 0.5, CW, 0.4)
    set_run(tf.paragraphs[0].add_run(), kicker.upper(), 13, TERRA, BODY, True)
    _, tf2 = textbox(slide, MARGIN, 0.86, CW, 0.85)
    set_run(tf2.paragraphs[0].add_run(), title, title_size, BROWN, TITLE_FONT, True)
    rect(slide, MARGIN, 1.66, 0.85, 0.055, TERRA)


def footer(slide, n):
    rect(slide, MARGIN, 7.02, CW, 0.014, LINE)
    _, tf = textbox(slide, MARGIN, 7.06, 8, 0.3)
    set_run(tf.paragraphs[0].add_run(),
            "Proximity-Based Outlier Detection", 10, SUBTLE)
    _, tf2 = textbox(slide, MARGIN + CW - 1.4, 7.06, 1.4, 0.3)
    tf2.paragraphs[0].alignment = PP_ALIGN.RIGHT
    set_run(tf2.paragraphs[0].add_run(), f"{n:02d}", 10, SUBTLE)


def bullets(slide, items, l, t, w, h, size=16, gap=10):
    tb, tf = textbox(slide, l, t, w, h)
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        p.line_spacing = 1.05
        rm = p.add_run()
        set_run(rm, "●  ", size - 4, AMBER, BODY, True)
        if isinstance(item, tuple):
            head, desc = item
            set_run(p.add_run(), head + " ", size, TERRA, BODY, True)
            if desc:
                set_run(p.add_run(), desc, size, INK, BODY)
        else:
            set_run(p.add_run(), item, size, INK, BODY)
    return tb


def picture(slide, path, l, t, w, region_h=None, region_t=None):
    p = slide.shapes.add_picture(path, Inches(l), Inches(t), width=Inches(w))
    if region_h is not None:
        rt = region_t if region_t is not None else t
        p.top = Emu(int(Inches(rt) + (Inches(region_h) - p.height) / 2))
    return p


def picture_h(slide, path, l, t, w):
    """Add a picture at width w, returning (shape, height_in_inches)."""
    p = slide.shapes.add_picture(path, Inches(l), Inches(t), width=Inches(w))
    return p, p.height / 914400.0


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
    set_run(tf.paragraphs[0].add_run(), emoji, 26, INK, EMOJI)
    p1 = tf.add_paragraph()
    p1.space_before = Pt(4)
    set_run(p1.add_run(), head, 14.5, BROWN, BODY, True)
    p2 = tf.add_paragraph()
    p2.space_before = Pt(2)
    p2.line_spacing = 1.05
    set_run(p2.add_run(), body, 11.5, INK, BODY)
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


def caption(slide, text, l, t, w, size=12, color=SUBTLE, align=PP_ALIGN.CENTER,
           italic=True, bold=False):
    _, tf = textbox(slide, l, t, w, 0.4)
    tf.paragraphs[0].alignment = align
    set_run(tf.paragraphs[0].add_run(), text, size, color, BODY, bold, italic)


def quote_box(slide, l, t, w, h, quote, citation):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(l), Inches(t),
                               Inches(w), Inches(h))
    s.adjustments[0] = 0.06
    s.fill.solid()
    s.fill.fore_color.rgb = CARD2
    s.line.color.rgb = TERRA
    s.line.width = Pt(1.25)
    no_shadow(s)
    tf = s.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.3)
    tf.margin_right = Inches(0.3)
    p = tf.paragraphs[0]
    set_run(p.add_run(), quote, 17, BROWN, TITLE_FONT, False, True)
    p2 = tf.add_paragraph()
    p2.space_before = Pt(8)
    set_run(p2.add_run(), "— " + citation, 13, SUBTLE, BODY, True, True)
    return s


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


# --------------------------------------------------------------------------- #
# Morph transition (verified against PowerPoint's own generated XML) +
# fade-in entrance animations
# --------------------------------------------------------------------------- #
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
MC_NS = "http://schemas.openxmlformats.org/markup-compatibility/2006"
P159_NS = "http://schemas.microsoft.com/office/powerpoint/2015/09/main"
P14_NS = "http://schemas.microsoft.com/office/powerpoint/2010/main"


def add_morph_transition(slide, dur_ms=1000, speed="slow"):
    sld = slide._element
    for tag in (qn("p:transition"), f"{{{MC_NS}}}AlternateContent"):
        for ex in sld.findall(tag):
            sld.remove(ex)
    xml = (
        f'<mc:AlternateContent xmlns:mc="{MC_NS}">'
        f'<mc:Choice xmlns:p159="{P159_NS}" Requires="p159">'
        f'<p:transition xmlns:p="{P_NS}" spd="{speed}" '
        f'xmlns:p14="{P14_NS}" p14:dur="{dur_ms}">'
        f'<p159:morph option="byObject"/></p:transition>'
        f'</mc:Choice>'
        f'<mc:Fallback><p:transition xmlns:p="{P_NS}" spd="{speed}">'
        f'<p:fade/></p:transition></mc:Fallback>'
        f'</mc:AlternateContent>'
    )
    node = parse_xml(xml)
    clr = sld.find(qn("p:clrMapOvr"))
    (clr if clr is not None else sld.find(qn("p:cSld"))).addnext(node)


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


def finish(slide, n, targets):
    if n:
        footer(slide, n)
    add_morph_transition(slide)
    if ANIMATE:
        animate_fade_in(slide, targets)


# --------------------------------------------------------------------------- #
# Slides
# --------------------------------------------------------------------------- #
def slide_title(prs, fig):
    s = blank(prs)
    oval(s, 10.3, -1.9, 4.0, LIGHT_AMBER)
    oval(s, -1.7, 5.4, 3.4, LIGHT_TERRA)
    _, tf = textbox(s, MARGIN, 1.55, CW, 0.4)
    set_run(tf.paragraphs[0].add_run(),
            "ADVANCED DATA MINING", 14, TERRA, BODY, True)
    _, tf2 = textbox(s, MARGIN, 2.0, CW, 1.6)
    set_run(tf2.paragraphs[0].add_run(),
            "Proximity-Based Outlier Detection", 42, BROWN, TITLE_FONT, True)
    _, tf3 = textbox(s, MARGIN, 3.35, CW, 0.6)
    set_run(tf3.paragraphs[0].add_run(),
            "A Study of Distance-Based and Density-Based Approaches", 20,
            INK, BODY, False, True)
    rect(s, MARGIN, 4.15, 1.1, 0.05, TERRA)
    _, tf4 = textbox(s, MARGIN, 6.15, CW, 0.9)
    set_run(tf4.paragraphs[0].add_run(), "Renold Stephen", 16, INK, BODY, True)
    p = tf4.add_paragraph()
    set_run(p.add_run(),
            "Advanced Data Mining  ·  Christ University", 13, SUBTLE, BODY)
    add_morph_transition(s)


def slide_intro(prs, fig):
    s = blank(prs)
    header(s, "1. Introduction", "Defining the Outlier")
    q = quote_box(s, MARGIN, 2.0, CW, 1.15,
                 "An outlier is an observation that deviates so much from "
                 "other observations as to arouse suspicion that it was "
                 "generated by a different mechanism.",
                 "D. Hawkins, Identification of Outliers (1980)")
    bl = bullets(s, [
        ("Outliers form a small fraction of a dataset,",
         "yet they often carry disproportionate significance — a single "
         "fraudulent transaction or failing sensor reading can matter more "
         "than thousands of ordinary ones."),
        ("Outlier detection identifies such observations automatically,",
         "typically without prior labels indicating which points are "
         "anomalous — it is fundamentally an unsupervised learning task."),
        ("Three broad categories are recognised:",
         "global outliers (anomalous with respect to the whole dataset), "
         "contextual outliers (anomalous only within a specific context), "
         "and collective outliers (a group that is anomalous jointly)."),
        ("This presentation addresses global, point-wise outliers,",
         "identified through proximity — the relative closeness of points "
         "in feature space."),
    ], MARGIN, 3.35, CW, 3.6, size=15.5, gap=9)
    notes(s, "Start from Hawkins' 1980 definition — an outlier looks like it "
             "came from a different process. Outliers are rare but "
             "high-impact: one fraud case, one failing sensor. Detection is "
             "unsupervised — we usually do not have labels telling us which "
             "points are anomalous ahead of time. Mention the three "
             "textbook categories (global, contextual, collective) but note "
             "we focus on global, point-wise outliers for the rest of the "
             "talk, detected via proximity in feature space.")
    finish(s, 2, [q, bl])


def slide_motivation(prs, fig):
    s = blank(prs)
    header(s, "2. Motivation", "Applications of Outlier Detection")
    data = [
        ("💳", "Fraud Detection",
         "Credit-card and insurance fraud transactions deviate from an "
         "individual's established spending pattern.", TERRA),
        ("🛰️", "Sensor & Equipment Monitoring",
         "Faulty sensors and failing machinery produce readings that drift "
         "outside the normal operating envelope.", AMBER),
        ("🛡️", "Network Intrusion Detection",
         "Malicious network traffic is typically measurably different from "
         "the bulk of legitimate connections.", GREEN_D),
        ("🩺", "Clinical Diagnostics",
         "Abnormal vital signs or laboratory values can serve as early "
         "indicators of an underlying medical condition.", BROWN),
    ]
    w, gap, t, h = 2.62, 0.35, 2.15, 3.1
    cards = []
    for i, (e, hd, bd, ac) in enumerate(data):
        cards.append(card(s, MARGIN + i * (w + gap), t, w, h, e, hd, bd, ac))
    caption(s,
           "In each setting the anomaly is rare, unlabelled in advance, and "
           "defined only by its deviation from the majority — precisely the "
           "setting proximity-based methods address.",
           MARGIN, 5.55, CW, 15, BROWN, italic=True)
    notes(s, "Four representative application domains. Fraud detection: a "
             "transaction that departs from a customer's normal pattern. "
             "Sensor monitoring: equipment readings drifting from the normal "
             "envelope — predictive maintenance. Network intrusion: attack "
             "traffic differs statistically from legitimate traffic. "
             "Clinical diagnostics: abnormal vitals as an early warning. "
             "Common thread across all four: the anomaly is rare, we don't "
             "have labels for it in advance, and it is defined purely by its "
             "deviation from the majority — which is exactly what "
             "proximity-based detection exploits.")
    finish(s, 3, cards)


def slide_principle(prs, fig):
    s = blank(prs)
    header(s, "3. Foundational Principle", "The Proximity Assumption")
    img = picture(s, fig["neighbours"], 7.05, 2.05, 5.35, region_h=3.35)
    fpic = picture(s, fig["f_euclid"], 7.05, 5.55, 5.35)
    bl = bullets(s, [
        ("A single working assumption:",
         "normal instances lie in dense neighbourhoods, while outliers lie "
         "far from their nearest neighbours."),
        ("Closeness is quantified by a distance metric;",
         "the Euclidean distance (shown right) is the most common choice."),
        ("Unlike statistical, model-based methods,",
         "proximity-based methods assume no underlying probability "
         "distribution — the geometry of the data alone is sufficient."),
        ("This generality is powerful,",
         "but results depend heavily on the choice of distance metric and "
         "on proper feature scaling, discussed later in this talk."),
    ], MARGIN, 2.1, 5.85, 4.2, size=15.5, gap=11)
    notes(s, "The core assumption behind every method in this family: normal "
             "points sit in dense neighbourhoods, outliers sit far from "
             "their nearest neighbours. We need a distance metric to make "
             "'close' and 'far' precise — Euclidean distance is the usual "
             "default. Contrast with statistical methods: those need a "
             "fitted probability distribution; proximity-based methods need "
             "none, only the geometry of the points. Trade-off: this "
             "generality is powerful, but it makes the method sensitive to "
             "the choice of metric and to feature scaling, which we return "
             "to near the end.")
    finish(s, 4, [img, fpic, bl])


def slide_taxonomy(prs, fig):
    s = blank(prs)
    header(s, "4. Taxonomy", "Approaches to Outlier Detection")
    box(s, 5.17, 1.95, 3.0, 0.66, "Outlier Detection", BROWN, CARD, 15)
    labels = ["Statistical", "Proximity-Based", "Clustering", "Reconstruction"]
    w2, gap2, y2 = 2.6, 0.376, 3.05
    xs = [MARGIN + i * (w2 + gap2) for i in range(4)]
    boxes = []
    for i, lab in enumerate(labels):
        connect(s, 6.67, 2.61, xs[i] + w2 / 2, y2)
        if lab == "Proximity-Based":
            b = box(s, xs[i], y2, w2, 0.66, lab, TERRA, CARD, 14)
        else:
            b = box(s, xs[i], y2, w2, 0.66, lab, CARD2, SUBTLE, 13)
        boxes.append(b)
    prox_cx = xs[1] + w2 / 2
    y3 = 4.4
    dcx, ecx = prox_cx - 1.5, prox_cx + 1.5
    connect(s, prox_cx, y2 + 0.66, dcx, y3)
    connect(s, prox_cx, y2 + 0.66, ecx, y3)
    b1 = box(s, dcx - 1.3, y3, 2.6, 0.66, "Distance-Based", CARD, TERRA, 14, TERRA)
    b2 = box(s, ecx - 1.3, y3, 2.6, 0.66, "Density-Based", CARD, AMBER, 14, AMBER)
    caption(s, "k-distance · DB(ε, π)", dcx - 1.5, y3 + 0.7, 3.0, 12)
    caption(s, "LOF and its variants", ecx - 1.5, y3 + 0.7, 3.0, 12)
    bl = bullets(s, [
        ("Statistical methods", "fit a probability model and flag "
         "observations of low likelihood."),
        ("Clustering-based methods", "flag points that do not belong to "
         "any well-formed cluster."),
        ("Reconstruction-based methods", "(e.g. PCA, autoencoders) flag "
         "points poorly reconstructed from a learned low-dimensional "
         "representation."),
        ("Proximity-based methods — this talk's focus —",
         "flag points using distance or density relative to their "
         "neighbours."),
    ], MARGIN, 5.55, CW, 1.5, size=12.5, gap=3)
    notes(s, "Outlier detection methods are usually grouped into four "
             "families. Statistical methods fit a probability model and "
             "flag low-likelihood points — but need a distributional "
             "assumption. Clustering-based methods run a clustering "
             "algorithm and call unclustered points outliers. "
             "Reconstruction-based methods, like PCA or autoencoders, flag "
             "points that reconstruct poorly from a learned low-dimensional "
             "model. Our focus, proximity-based methods, use only distance "
             "or density relative to neighbours, and split further into "
             "distance-based and density-based — the next two sections.")
    finish(s, 5, boxes + [b1, b2, bl])


def slide_distance(prs, fig):
    s = blank(prs)
    header(s, "5. Distance-Based Methods", "k-Distance and DB(ε, π) Outliers",
          title_size=27)
    bl = bullets(s, [
        ("The k-distance of a point p", "is its distance to the k-th "
         "nearest neighbour; a large k-distance indicates isolation from "
         "the rest of the data."),
        ("Knorr and Ng (1998) formalised this", "with the DB(ε, π) "
         "definition: p is an outlier if at most a (1−π) fraction of "
         "points lie within distance ε of it."),
        ("In practice,", "points are ranked by k-distance (or the mean "
         "distance to their k nearest neighbours), and the top-scoring "
         "points are flagged."),
        ("These methods need no distributional assumptions",
         "and are simple to implement, but rely on a single global "
         "threshold applied uniformly across the entire dataset."),
    ], MARGIN, 2.05, 5.7, 4.5, size=14.5, gap=11)
    f1, h1 = picture_h(s, fig["f_kdist"], 7.35, 2.0, 4.3)
    f2, h2 = picture_h(s, fig["f_db"], 7.35, 2.0 + h1 + 0.1, 4.3)
    gtop = 2.0 + h1 + 0.1 + h2 + 0.16
    gpic, gh = picture_h(s, fig["knn"], 7.35, gtop, 4.3)
    notes(s, "Two classic distance-based formulations. First, k-distance: "
             "how far is a point from its k-th nearest neighbour — a large "
             "value signals isolation. Second, Knorr and Ng's 1998 DB(ε,π) "
             "definition: flag p if at most a (1−π) fraction of the dataset "
             "lies within ε of it, i.e. p has too few close neighbours. In "
             "practice we just rank all points by k-distance and take the "
             "top few. Watch the animation: the radius grows until it "
             "captures k=5 neighbours — the isolated point on the right "
             "needs a far larger radius, exposing it as an outlier. The "
             "catch: one global radius or k is applied everywhere, which is "
             "the limitation we examine next.")
    finish(s, 6, [bl, f1, f2, gpic])


def slide_limitation(prs, fig):
    s = blank(prs)
    header(s, "6. Limitations", "The Problem of Varying Density")
    bl = bullets(s, [
        ("Real datasets often contain regions of different density —",
         "some clusters are tightly packed, others are naturally sparse."),
        ("A single global threshold cannot serve both regions correctly:",
         "a point moderately far from a dense cluster may still be closer, "
         "in absolute terms, than the typical spacing inside a sparse "
         "cluster."),
        ("Consequently, global distance-based methods can simultaneously",
         "miss genuine local outliers and misclassify normal points in "
         "sparse regions as outliers."),
        ("This motivates a shift",
         "from an absolute distance measure to a relative, density-based "
         "measure — the subject of the next section."),
    ], MARGIN, 2.1, 5.8, 4.4, size=15.5, gap=13)
    gpic, gh = picture_h(s, fig["limitation"], 7.0, 2.0, 5.55)
    notes(s, "The key weakness of every distance-based method: real data has "
             "regions of different density. Watch the animation — the same "
             "radius ε is tested on two points. On a normal point sitting in "
             "the naturally sparse cluster, that radius captures very few "
             "neighbours, so the method wrongly flags it. On the true local "
             "outlier sitting just outside the dense cluster, that same "
             "radius captures many neighbours from the dense cluster, so the "
             "method misses it entirely. One global threshold simply cannot "
             "serve regions of different density — we need a *relative*, "
             "density-based measure instead.")
    finish(s, 7, [bl, gpic])


def slide_lof(prs, fig):
    s = blank(prs)
    header(s, "7. Density-Based Methods", "The Local Outlier Factor (LOF)",
          title_size=27)
    f1, h1 = picture_h(s, fig["f_reach"], MARGIN, 1.98, 5.3)
    f2, h2 = picture_h(s, fig["f_lrd"], MARGIN, 1.98 + h1 + 0.06, 5.3)
    f3, h3 = picture_h(s, fig["f_lof"], MARGIN, 1.98 + h1 + h2 + 0.12, 5.3)
    gpic, gh = picture_h(s, fig["lof"], 6.95, 1.98, 5.3)
    citation = caption(s, "Breunig, Kriegel, Ng & Sander, 2000",
                       6.95, 1.98 + gh + 0.06, 5.3, 11, SUBTLE,
                       align=PP_ALIGN.RIGHT)
    rect(s, MARGIN, 6.32, CW, 0.012, LINE)
    interp = caption(
        s, "LOF ≈ 1  →  density comparable to neighbours (normal).      "
           "LOF ≫ 1  →  markedly sparser than neighbours (local outlier).",
        MARGIN, 6.45, CW, 13, BROWN, align=PP_ALIGN.CENTER,
        italic=True, bold=True)
    notes(s, "Breunig et al. (2000) proposed LOF to fix the varying-density "
             "problem, by comparing local density rather than using an "
             "absolute threshold. Reachability distance smooths out small "
             "fluctuations within a neighbourhood. Local reachability "
             "density, lrd, is the inverse of the average reachability "
             "distance to a point's neighbours — a local density estimate. "
             "LOF itself is the average ratio of a point's neighbours' "
             "density to its own density. Interpretation: LOF close to 1 "
             "means the point fits its neighbourhood; LOF much greater than "
             "1 means the point's neighbourhood is far emptier than its "
             "neighbours' neighbourhoods — a local outlier. Watch the "
             "animation: the starred point scores LOF ≫ 1 next to the dense "
             "cluster, while an equally-sparse point deep in the sparse "
             "cluster scores LOF ≈ 1 — correctly judged relative to its own "
             "surroundings.")
    finish(s, 8, [f1, f2, f3, interp, gpic, citation])


def slide_comparison(prs, fig):
    s = blank(prs)
    header(s, "8. Comparative Analysis",
          "Distance-Based versus Density-Based Methods", title_size=27)
    rows = [
        ("Criterion", "Distance-Based", "Density-Based"),
        ("Formal basis", "k-distance  ·  DB(ε, π)", "Local Outlier Factor (LOF)"),
        ("Underlying measure", "Absolute distance to neighbours",
         "Relative density compared to neighbours"),
        ("Assumption", "Roughly uniform density across the data",
         "Density may vary across regions"),
        ("Strength", "Simple and computationally light",
         "Detects local outliers global methods miss"),
        ("Weakness", "Coarse under varying density",
         "Additional computation; less intuitive to explain"),
        ("Representative methods", "k-NN outlier detection · Knorr & Ng (1998)",
         "LOF (Breunig et al., 2000) · COF · LOCI · LoOP"),
    ]
    gf = s.shapes.add_table(len(rows), 3, Inches(MARGIN), Inches(2.0),
                            Inches(CW), Inches(4.35))
    tbl = gf.table
    tbl.first_row = False
    tbl.columns[0].width = Inches(2.3)
    tbl.columns[1].width = Inches(4.615)
    tbl.columns[2].width = Inches(4.615)
    for r, (c0, c1, c2) in enumerate(rows):
        for c, text in enumerate((c0, c1, c2)):
            cell = tbl.cell(r, c)
            cell.margin_left = cell.margin_right = Inches(0.14)
            cell.margin_top = cell.margin_bottom = Inches(0.06)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            cell.text_frame.word_wrap = True
            if r == 0 and c == 1:
                cell.fill.solid(); cell.fill.fore_color.rgb = TERRA
                set_run(p.add_run(), text, 14.5, CARD, BODY, True)
            elif r == 0 and c == 2:
                cell.fill.solid(); cell.fill.fore_color.rgb = AMBER
                set_run(p.add_run(), text, 14.5, CARD, BODY, True)
            elif c == 0:
                cell.fill.solid(); cell.fill.fore_color.rgb = CARD2
                set_run(p.add_run(), text, 12.5, BROWN, BODY, True)
            else:
                cell.fill.solid(); cell.fill.fore_color.rgb = CARD
                set_run(p.add_run(), text, 12.5, INK, BODY)
    notes(s, "A side-by-side summary. Both formal bases were introduced "
             "earlier. The key structural difference: distance-based uses an "
             "absolute distance to neighbours, assuming roughly uniform "
             "density; density-based uses a relative comparison, allowing "
             "for varying density. Distance-based is simpler and cheaper; "
             "density-based is more expensive but strictly more general. In "
             "practice: start with distance-based if you can assume fairly "
             "uniform density, move to LOF (or a variant) when you suspect "
             "regions of different density.")
    finish(s, 9, [gf])


def slide_practical(prs, fig):
    s = blank(prs)
    header(s, "9. Practical Considerations",
          "Parameter Selection and Computational Complexity", title_size=25)
    data = [
        ("📏", "Feature Scaling",
         "Standardise features first — otherwise features on larger "
         "numeric scales dominate the distance computation.", TERRA),
        ("🎚️", "Choice of k",
         "Small k gives a noisy, highly local estimate; large k smooths "
         "the estimate but may dilute small outlier clusters.", AMBER),
        ("📐", "Dimensionality",
         "In high dimensions, distances between points tend to converge "
         "(Beyer et al., 1999), weakening discriminative power.", GREEN_D),
        ("⚙️", "Computational Complexity",
         "Naive pairwise search costs O(n²); k-d trees, ball trees, or "
         "approximate nearest-neighbour search scale to large n.", BROWN),
    ]
    w, gap, t, h = 2.62, 0.35, 2.15, 3.5
    cards = []
    for i, (e, hd, bd, ac) in enumerate(data):
        cards.append(card(s, MARGIN + i * (w + gap), t, w, h, e, hd, bd, ac))
    notes(s, "Four practical issues that determine whether these methods "
             "work well in a real deployment. First, feature scaling: always "
             "standardise, since raw distance is dominated by whichever "
             "feature has the largest numeric range. Second, choice of k: a "
             "small-k versus large-k trade-off between sensitivity and "
             "stability. Third, dimensionality: in high dimensions, "
             "pairwise distances tend to converge toward each other — the "
             "curse of dimensionality — so nearest-neighbour notions become "
             "less meaningful; feature selection or subspace methods help. "
             "Fourth, complexity: naive computation is O(n²), so real "
             "systems use spatial indexes or approximate search to scale.")
    finish(s, 10, cards)


def slide_conclusion(prs, fig):
    s = blank(prs)
    header(s, "10. Conclusion", "Summary and Key Takeaways")
    bl = bullets(s, [
        ("An outlier", "is a data point that deviates substantially from "
         "the majority of observations, typically identified without "
         "labelled examples."),
        ("Proximity-based methods", "operationalise this directly through "
         "distance or density in feature space — broadly applicable and "
         "largely assumption-free."),
        ("Distance-based methods —", "k-distance and DB(ε, π) — are simple "
         "and effective when density is roughly uniform across the dataset."),
        ("Density-based methods, principally LOF,", "generalise this idea "
         "to varying density by comparing local density to neighbouring "
         "local density."),
        ("Effective use in practice", "requires attention to feature "
         "scaling, the choice of k, and the dimensionality of the data."),
    ], MARGIN, 2.05, CW, 3.9, size=15.5, gap=10)
    rect(s, MARGIN, 6.15, CW, 0.014, LINE)
    caption(s,
           "Hawkins (1980)  ·  Knorr & Ng (1998)  ·  Breunig, Kriegel, Ng & "
           "Sander (2000)  ·  Ramaswamy, Rastogi & Shim (2000)  ·  "
           "Aggarwal, Outlier Analysis (2017)",
           MARGIN, 6.28, CW, 11, SUBTLE, align=PP_ALIGN.LEFT, italic=True)
    notes(s, "To summarise: an outlier deviates substantially from the "
             "majority, and we usually must find it without labels. "
             "Proximity-based methods do this directly through distance or "
             "density, making them broadly applicable with minimal "
             "assumptions. Distance-based methods are simple and effective "
             "under roughly uniform density; LOF and its density-based "
             "relatives generalise this to varying density. Getting good "
             "results in practice depends on scaling features properly, "
             "choosing k sensibly, and being mindful of dimensionality. "
             "Thank you — happy to take questions.")
    finish(s, 11, [bl])


# --------------------------------------------------------------------------- #
def build():
    fig = make_figures.make_all()
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    for builder in [slide_title, slide_intro, slide_motivation, slide_principle,
                    slide_taxonomy, slide_distance, slide_limitation, slide_lof,
                    slide_comparison, slide_practical, slide_conclusion]:
        builder(prs, fig)
    prs.save(OUT)
    print(f"Saved {OUT}  ({len(prs.slides)} slides, ANIMATE={ANIMATE})")


if __name__ == "__main__":
    build()
