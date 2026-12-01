"""Build the final deck from the group's 23-slide deck.

- fixes: typos, the code-release claim (DeepMind released a minimal
  implementation in Nov 2026), roadmap, page numbers, references
- adds 4 slides on our extension (idea, setup, results, analysis), cloned from
  existing slides so the styling matches exactly
- updates the conclusion with our finding

Text that depends on the experiment lives in results_text.json.

  python3 build_slides.py && python3 to_gt.py
"""
import json
import os

from pptx import Presentation
from pptx.util import Emu, Inches

from pptx_tools import (clone_slide, delete_shape, move_slide, replace_in_runs,
                        set_paragraphs, set_text, shape_by_name)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(HERE, "orig.pptx")
OUT = os.path.join(HERE, "_base.pptx")  # restyled onto the GT template by to_gt.py
FIG = os.path.join(ROOT, "results", "figures")
R = json.load(open(os.path.join(HERE, "results_text.json")))

prs = Presentation(SRC)
S = list(prs.slides)  # original slides, 0-based

# ---------------------------------------------------------------- fixes
s2 = S[1]
for name, txt in [("Text 3", "01 · ~1.5 min"), ("Text 7", "02 · ~1 min"),
                  ("Text 11", "03 · ~1 min"), ("Text 15", "04 · ~2 min"),
                  ("Text 19", "05 · ~2 min"), ("Text 23", "06 · ~1.5 min"),
                  ("Text 27", "07 · ~1.5 min")]:
    set_text(s2, name, txt)
set_text(s2, "Text 29", "Strengths, weaknesses, and what we would ask the authors for")
set_text(s2, "Text 31", "08 · ~4 min · Our extension")
set_text(s2, "Text 32", "A UCB bandit inside DeepMind's released AlphaEvolve code, tested "
                        "against the official version and best-of-N")

assert replace_in_runs(S[14], "intial", "initial") == 1
# slide 16: code-release claim is out of date
n = replace_in_runs(
    S[15],
    "System code and prompts: the public repo holds a results notebook and says it does "
    "not contain code to run AlphaEvolve",
    "System code: at publication only a results notebook was public; a minimal "
    "implementation followed in Nov 2026, but not the production system")
assert n == 1, n
# slide 21: same claim
set_text(S[20], "Text 9", "The paper shipped without code; a minimal version came 17 "
                          "months later. Compute, cost and settings are still unreported.")
shape_by_name(S[20], "Text 9").height = Inches(1.6)
shape_by_name(s2, "Text 32").height = Inches(1.2)
# slide 22 (conclusion)
set_text(S[21], "Text 2", R["conclusion_paragraph"])
shape_by_name(S[21], "Text 2").height = Inches(1.45)
# references
refs = shape_by_name(S[22], "Text 2")
old = [p.text for p in refs.text_frame.paragraphs]
set_paragraphs(refs, old + [
    "Google DeepMind. github.com/google-deepmind/alphaevolve, minimal implementation, Nov 2026",
    "Auer, Cesa-Bianchi, Fischer. Finite-time analysis of the multiarmed bandit problem. 2002",
])

# ---------------------------------------------------------------- new slides
# N1: the idea (clone of slide 21's three-card layout)
n1 = clone_slide(prs, S[20])
set_text(n1, "Text 0", "OUR EXTENSION · THE IDEA")
set_text(n1, "Text 1", "We let AlphaEvolve learn which instruction to give")
set_text(n1, "Text 4", "Today: a coin flip")
set_text(n1, "Text 5", "DeepMind's released code picks one of five fixed instructions at "
                       "random every step: combine, crazy idea, Crazy with a capital C, "
                       "new idea, optimization idea.")
set_text(n1, "Text 8", "Ours: a UCB1 bandit")
set_text(n1, "Text 9", "Each instruction is an arm. Pick the one with the best mean reward "
                       "+ c·√(ln t / n). Reward = 1 if the child program beats its parent.")
set_text(n1, "Text 12", "Nothing else changes")
set_text(n1, "Text 13", "Same template, diffs, database, problem and budget, about 60 lines. "
                        "We also add best-of-N, the equal-budget baseline the paper skipped.")
for t in ("Text 5", "Text 9", "Text 13"):
    shape_by_name(n1, t).height = Inches(2.2)
set_text(n1, "Text 14", "Source: github.com/google-deepmind/alphaevolve, src/components/prompting.py")

# N2: setup (clone of slide 16's two panels)
n2 = clone_slide(prs, S[15])
set_text(n2, "Text 0", "OUR EXTENSION · SETUP")
set_text(n2, "Text 1", "Run on DeepMind's own code, locally and for free")
for icon in ("Image 0", "Image 1"):
    delete_shape(n2, icon)
for name, x in (("Text 3", "Text 4"), ("Text 6", "Text 7")):
    shape_by_name(n2, name).left = shape_by_name(n2, x).left
    shape_by_name(n2, name).width = Inches(5.0)
set_text(n2, "Text 3", "Kept exactly as released")
set_paragraphs(shape_by_name(n2, "Text 4"), [
    "Official step loop, prompt template and SEARCH/REPLACE diffs",
    "GreedyAndIslandsDatabase with 5 islands",
    "Bundled task: 28 circles in a unit square, maximise the sum of radii (start: 0.96)",
    "Default budget: 100 LLM calls, 4 parallel workers",
])
set_text(n2, "Text 6", "What we swapped or added")
set_paragraphs(shape_by_name(n2, "Text 7"), [
    "Gemini → Qwen2.5-Coder 7B on a laptop via Ollama ($0)",
    "Docker → local subprocess that reuses the official scoring code",
    "3 conditions × 5 seeds, run side by side under the same load",
    "Every call logged: instruction, outcome, tokens (all logs in our repo)",
])
shape_by_name(n2, "Text 4").height = Inches(3.2)
shape_by_name(n2, "Text 7").height = Inches(3.2)
set_text(n2, "Text 8", "Code: github.com/vishruthanand08/alphaevolve-strategy-bandit · official repo at commit c426949")
shape_by_name(n2, "Text 8").width = Inches(9.5)

# N3: results (clone of slide 12: chart + three cards)
n3 = clone_slide(prs, S[11])
set_text(n3, "Text 0", "OUR EXTENSION · RESULTS")
set_text(n3, "Text 1", R["results_title"])
pic = shape_by_name(n3, "Picture 15")
x, y, w = pic.left, pic.top, pic.width
pic._element.getparent().remove(pic._element)
n3.shapes.add_picture(os.path.join(FIG, "slide_results.png"), x, y, width=w)
set_text(n3, "Text 3", R["results_big"])
set_text(n3, "Text 4", R["results_big_caption"])
set_text(n3, "Text 5", R["results_card2"])
set_text(n3, "Text 6", R["results_card3"])
set_text(n3, "Text 7", "Mean ± sd over 5 seeds; 100 LLM calls per run; our logs")

# N4: why (clone of slide 15: banner + figure + notes)
n4 = clone_slide(prs, S[14])
set_text(n4, "Text 0", "OUR EXTENSION · ANALYSIS")
set_text(n4, "Text 1", R["analysis_title"])
set_text(n4, "Text 2", R["analysis_banner"])
pic = shape_by_name(n4, "Picture 12")
panel = shape_by_name(n4, "Shape 3")
pic._element.getparent().remove(pic._element)
img = os.path.join(FIG, R["analysis_figure"])
from PIL import Image  # noqa: E402
iw, ih = Image.open(img).size
max_w, max_h = panel.width - Inches(0.3), panel.height - Inches(0.3)
scale = min(max_w / iw, max_h / ih)
pw, ph = int(iw * scale), int(ih * scale)
n4.shapes.add_picture(img, panel.left + (panel.width - pw) // 2,
                      panel.top + (panel.height - ph) // 2, pw, ph)
set_paragraphs(shape_by_name(n4, "Text 4"), [R["analysis_note1"]])
set_paragraphs(shape_by_name(n4, "Text 5"), R["analysis_bullets"])
set_text(n4, "Text 7", "Our logs, 1,500 LLM calls")

# order: originals 1-21, N1-N4, conclusion, references
for i, s in enumerate([n1, n2, n3, n4]):
    move_slide(prs, s, 21 + i)

# ---------------------------------------------------------------- page numbers
for i, s in enumerate(prs.slides, 1):
    for sh in s.shapes:
        if (sh.has_text_frame and sh.text_frame.text.strip().isdigit()
                and sh.left > Inches(11) and sh.top > Inches(6.5)):
            set_text(s, sh.name, str(i))

os.makedirs(os.path.dirname(OUT), exist_ok=True)
prs.save(OUT)
print("saved", OUT, "slides:", len(prs.slides))
