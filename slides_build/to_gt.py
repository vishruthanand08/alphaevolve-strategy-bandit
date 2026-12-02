"""Move the final deck onto the official Georgia Tech template.

Every slide's shapes, images and speaker notes are copied onto the template's
white content layout ("Blank", GT logo bottom-right); slide 1 uses the GT
title layout. Colours and fonts are mapped to GT's brand palette and Roboto
(embedded in the template).

  python3 build_slides.py && python3 to_gt.py

Needs the template at ~/Downloads/georgia-tech-ppt-2022-rev.pptx.
"""
import copy
import io
import os

import numpy as np
from matplotlib.colors import hsv_to_rgb, rgb_to_hsv
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(HERE, "_base.pptx")
TEMPLATE = os.path.expanduser("~/Downloads/georgia-tech-ppt-2022-rev.pptx")
OUT = os.path.join(ROOT, "deliverables", "AlphaEvolve Final Presentation.pptx")

NAVY, GOLD, DKGOLD, GRAY, TEAL = "003057", "B3A369", "857437", "54585A", "008C95"
DARK_SLIDES = {7, 16, 23, 26}  # had navy / orange backgrounds in the old design

# old colour -> GT colour, by (dark slide?, text or fill)
TEXT_LIGHT = {"12213A": NAVY, "C9552B": DKGOLD, "A8431F": DKGOLD, "2A7F8E": TEAL,
              "3E4A5B": GRAY, "4A5568": GRAY, "5A6B80": GRAY, "6B7684": "6F7376",
              "E39A7A": GOLD, "C9D3DE": "E5E8EC", "8FA3B8": "B7BEC6", "F7F4EC": "FFFFFF",
              "FFFDF8": "FFFFFF", "7FC8A9": GOLD, "F7D9CC": "FFFFFF", "121E31": NAVY,
              "1C2F4D": NAVY}
FILL_LIGHT = {"12213A": NAVY, "C9552B": DKGOLD, "A8431F": NAVY, "2A7F8E": TEAL,
              "F7F4EC": "F3F4F1", "FFFDF8": "F3F4F1", "E2DDD0": "D6DBD4", "CBCAC6": "D6DBD4",
              "C5C3BC": "BFC3C7", "E3F0F2": "E3F1F2", "F7D9CC": "F3EEDD", "F7E4DA": "F3EEDD",
              "1C2F4D": "00254A", "121E31": "00254A", "C9D3DE": "D6DBD4", "6B7684": "6F7376",
              "3E4A5B": GRAY, "E39A7A": GOLD, "8FA3B8": "B7BEC6", "7FC8A9": TEAL}
TEXT_DARK = dict(TEXT_LIGHT, **{"F7F4EC": NAVY, "FFFDF8": NAVY, "FFFFFF": NAVY,
                                "C9D3DE": GRAY, "CBCAC6": GRAY, "8FA3B8": "6F7376",
                                "F7D9CC": GRAY, "F7E4DA": GRAY, "E39A7A": DKGOLD,
                                "7FC8A9": TEAL, "C5C3BC": GRAY})
KICKER_DARK = {"F7D9CC": DKGOLD}  # slide 26 kicker
FILL_DARK = dict(FILL_LIGHT, **{"1C2F4D": "F3F4F1", "121E31": "F3F4F1", "A8431F": "F3F4F1",
                                "12213A": "F3F4F1", "C9552B": "F3F4F1", "8FA3B8": "D6DBD4",
                                "C9D3DE": "D6DBD4", "F7D9CC": "D6DBD4", "E39A7A": GOLD})
TEXT_TAGS = {qn("a:rPr"), qn("a:defRPr"), qn("a:endParaRPr")}
FONTS = {"Libre Baskerville": "Roboto", "IBM Plex Sans": "Roboto", "Arial": "Roboto"}
E = 914400


# pictures we drew ourselves in the old palette (slide, shape name); everything
# else (e.g. the paper's ablation figure on slide 15) is left untouched
OUR_CHARTS = {(12, "Picture 15"), (13, "Image 0"), (14, "Image 0"), (18, "Picture 16")}


def recolor_image(blob, dark):
    """Shift the old palette in a raster image to GT colours (keeps anti-aliasing)."""
    im = Image.open(io.BytesIO(blob)).convert("RGBA")
    a = np.asarray(im).astype(float) / 255
    hsv = rgb_to_hsv(a[..., :3])
    h, s_, v = hsv[..., 0] * 360, hsv[..., 1], hsv[..., 2]
    orange = (h >= 4) & (h <= 32) & (s_ > 0.25)
    teal = (h >= 178) & (h <= 198) & (s_ > 0.35)
    mint = (h >= 135) & (h <= 172) & (s_ > 0.2)
    navy = (h >= 205) & (h <= 232) & (v < 0.4) & (s_ > 0.3)
    cream = (s_ < 0.09) & (v > 0.94) & (h >= 30) & (h <= 60)
    out = hsv.copy()
    out[..., 0] = np.where(orange, 47 / 360, out[..., 0])
    out[..., 1] = np.where(orange, s_ * 0.75, out[..., 1])
    out[..., 2] = np.where(orange, v * 0.68, out[..., 2])
    out[..., 0] = np.where(teal | mint, 184 / 360, out[..., 0])
    out[..., 1] = np.where(teal, np.minimum(1, s_ * 1.5), np.where(mint, np.minimum(1, s_ * 1.8), out[..., 1]))
    out[..., 2] = np.where(mint, v * 0.7, out[..., 2])
    out[..., 0] = np.where(navy, 207 / 360, out[..., 0])
    out[..., 1] = np.where(navy, 1.0, out[..., 1])
    out[..., 2] = np.where(navy, np.minimum(1, v * 1.45), out[..., 2])
    rgb = hsv_to_rgb(out)
    rgb[cream] = 1.0
    if dark:  # light-on-dark icons would vanish on white: make them navy
        light = (s_ < 0.3) & (v > 0.8) & (a[..., 3] > 0)
        rgb[light] = np.array([0x00, 0x30, 0x57]) / 255
    res = np.dstack([rgb, a[..., 3:]])
    buf = io.BytesIO()
    Image.fromarray((res * 255).round().astype("uint8"), "RGBA").save(buf, "PNG")
    return buf.getvalue()


def is_text(el):
    p = el.getparent()
    while p is not None:
        if p.tag in TEXT_TAGS:
            return True
        if p.tag in (qn("p:spPr"), qn("a:ln")):
            return False
        p = p.getparent()
    return False


def recolor(el, dark):
    for c in el.iter(qn("a:srgbClr")):
        v = c.get("val").upper()
        if dark and is_text(c) and v in KICKER_DARK and el.get("_kicker"):
            c.set("val", KICKER_DARK[v])
            continue
        m = (TEXT_DARK if dark else TEXT_LIGHT) if is_text(c) else (FILL_DARK if dark else FILL_LIGHT)
        if v in m:
            c.set("val", m[v])
    for tag in ("a:latin", "a:ea", "a:cs"):
        for f in el.iter(qn(tag)):
            old = f.get("typeface")
            if old in FONTS:
                if old == "Libre Baskerville":
                    rpr = f.getparent()
                    if rpr.tag in TEXT_TAGS:
                        rpr.set("b", "1")
                        if rpr.get("sz") == "3200":
                            rpr.set("sz", "3000")
                f.set("typeface", FONTS[old])
                for a in ("panose", "pitchFamily", "charset"):
                    f.attrib.pop(a, None)


def strip_placeholder(el):
    for nvpr in el.iter(qn("p:nvPr")):
        ph = nvpr.find(qn("p:ph"))
        if ph is not None:
            nvpr.remove(ph)


def is_page_number(sh):
    return (sh.has_text_frame and sh.text_frame.text.strip().isdigit()
            and sh.left > Inches(11) and sh.top > Inches(6.5))


def layout(prs, name):
    for m in prs.slide_masters:
        for l in m.slide_layouts:
            if l.name == name:
                return l
    raise KeyError(name)


def add_text(slide, x, y, w, h, text, size, color, bold=False, align=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    if align:
        p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.size, r.font.bold, r.font.name = Pt(size), bold, "Roboto"
    r.font.color.rgb = RGBColor.from_string(color)
    return tb


def main():
    src = Presentation(SRC)
    prs = Presentation(TEMPLATE)
    # drop the template's 22 example slides
    lst = prs.slides._sldIdLst
    for sid in list(lst):
        prs.part.drop_rel(sid.rId)
        lst.remove(sid)

    blank = layout(prs, "Blank")
    for i, s in enumerate(src.slides, 1):
        dark = i in DARK_SLIDES
        if i == 1:
            d = prs.slides.add_slide(layout(prs, "Title Slide"))
            texts = {sh.name: sh.text_frame.text for sh in s.shapes if sh.has_text_frame}
            d.shapes.title.text = texts["Text 2"]
            d.placeholders[1].text = texts["Text 3"]
            add_text(d, 2.68, 1.45, 9.7, 0.3, texts["Text 1"], 12, DKGOLD, bold=True)
            add_text(d, 2.68, 5.6, 9.7, 0.6, texts["Text 4"], 11, GRAY)
            add_text(d, 2.68, 6.3, 7.8, 0.4, texts["Text 6"], 14, NAVY, bold=True)
        else:
            d = prs.slides.add_slide(blank)
            for ph in list(d.placeholders):  # date / slide-number placeholders
                ph._element.getparent().remove(ph._element)
            tree = d.shapes._spTree
            for sh in s.shapes:
                if is_page_number(sh):
                    continue
                el = copy.deepcopy(sh._element)
                strip_placeholder(el)
                small = min(sh.width, sh.height) < Inches(1.5)
                for blip in el.iter(qn("a:blip")):
                    rid = blip.get(qn("r:embed"))
                    blob = s.part.related_part(rid).blob
                    if small or (i, sh.name) in OUR_CHARTS:
                        blob = recolor_image(blob, dark)
                    _, new = d.part.get_or_add_image_part(io.BytesIO(blob))
                    blip.set(qn("r:embed"), new)
                if sh.name == "Text 0" and sh.top < Inches(1.0):
                    el.set("_kicker", "1")
                recolor(el, dark)
                el.attrib.pop("_kicker", None)
                tree.append(el)
            # footers: make room for the slide number (left) and GT logo (right)
            for sh in d.shapes:
                if sh.has_text_frame and sh.top > Inches(6.6) and sh.left < Inches(1.2):
                    sh.left = Inches(1.35)
                    sh.width = min(sh.width, Inches(9.2))
            if i == 10:  # the group's "DRL View" note had no font size and ran into the footer
                for sh in d.shapes:
                    if sh.name == "TextBox 26":
                        for p_ in sh.text_frame.paragraphs:
                            for r in p_.runs:
                                r.font.size, r.font.name = Pt(13), "Roboto"
                                r.font.color.rgb = RGBColor.from_string(NAVY)
            add_text(d, 0.42, 6.84, 0.8, 0.3, str(i), 12, NAVY, bold=True)
        # speaker notes
        if s.has_notes_slide and s.notes_slide.notes_text_frame.text.strip():
            d.notes_slide.notes_text_frame.text = (s.notes_slide.notes_text_frame.text
                                                   .replace("orange", "gold").replace("grey partner", "blue-grey partner"))
    prs.save(OUT)
    print("saved", OUT, len(prs.slides), "slides")


if __name__ == "__main__":
    main()
