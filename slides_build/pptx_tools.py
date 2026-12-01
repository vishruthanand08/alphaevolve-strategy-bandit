"""Small helpers for editing the deck while keeping its exact styling."""
import copy

from pptx.oxml.ns import qn

RT_IMAGE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"


def shape_by_name(slide, name):
    for sh in slide.shapes:
        if sh.name == name:
            return sh
    raise KeyError(name)


def set_paragraphs(shape, paras):
    """Replace a text frame's paragraphs, reusing the first paragraph's formatting.

    `paras` is a list; each item is a string or a list of (text, bold) runs.
    """
    txBody = shape.text_frame._txBody
    ps = txBody.findall(qn("a:p"))
    template = copy.deepcopy(ps[0])
    for p in ps:
        txBody.remove(p)
    for item in paras:
        runs = [(item, None)] if isinstance(item, str) else item
        p = copy.deepcopy(template)
        rs = p.findall(qn("a:r"))
        base = copy.deepcopy(rs[0]) if rs else None
        for r in rs:
            p.remove(r)
        for br in p.findall(qn("a:br")):
            p.remove(br)
        end = p.find(qn("a:endParaRPr"))
        for text, bold in runs:
            r = copy.deepcopy(base)
            r.find(qn("a:t")).text = text
            if bold is not None:
                r.find(qn("a:rPr")).set("b", "1" if bold else "0")
            if end is not None:
                end.addprevious(r)
            else:
                p.append(r)
        txBody.append(p)


def set_text(slide, name, text):
    set_paragraphs(shape_by_name(slide, name), text if isinstance(text, list) else [text])


def replace_in_runs(slide, old, new):
    """Replace a substring inside runs (keeps formatting). Returns count."""
    n = 0
    for sh in slide.shapes:
        if not sh.has_text_frame:
            continue
        for p in sh.text_frame.paragraphs:
            for r in p.runs:
                if old in r.text:
                    r.text = r.text.replace(old, new)
                    n += 1
    return n


def clone_slide(prs, src):
    """Append a copy of slide `src` (background, shapes, images) and return it."""
    dst = prs.slides.add_slide(src.slide_layout)
    for sh in list(dst.shapes):
        sh._element.getparent().remove(sh._element)
    src_cSld, dst_cSld = src._element.cSld, dst._element.cSld
    if src_cSld.bg is not None:
        dst_cSld.insert(0, copy.deepcopy(src_cSld.bg))
    rid_map = {}
    for rid, rel in src.part.rels.items():
        if rel.reltype == RT_IMAGE:
            rid_map[rid] = dst.part.relate_to(rel.target_part, RT_IMAGE)
    tree = dst.shapes._spTree
    for el in src.shapes._spTree.iterchildren():
        if el.tag in (qn("p:nvGrpSpPr"), qn("p:grpSpPr")):
            continue
        new = copy.deepcopy(el)
        for blip in new.iter(qn("a:blip")):
            old = blip.get(qn("r:embed"))
            if old in rid_map:
                blip.set(qn("r:embed"), rid_map[old])
        tree.append(new)
    return dst


def move_slide(prs, slide, new_index):
    lst = prs.slides._sldIdLst
    for sid in lst:
        if prs.slides.part.related_part(sid.rId) is slide.part:
            lst.remove(sid)
            lst.insert(new_index, sid)
            return
    raise ValueError("slide not found")


def delete_shape(slide, name):
    sh = shape_by_name(slide, name)
    sh._element.getparent().remove(sh._element)
