// Builds deliverables/AlphaEvolve Final Video Script.docx
//   cd script_build && node make_script.js
const fs = require("fs");
const path = require("path");
const { Document, Packer, Paragraph, TextRun, HeadingLevel } = require("docx");

const S = [
  ["Srikar · Background (slides 1–8)", [
    [1, "Today we're presenting AlphaEvolve, a system from Google DeepMind that uses language models to find better algorithms. The question is whether an AI model can do more than generate code once: what happens if you let it propose changes, test them, and keep improving what works? We'll cover where this approach came from, how AlphaEvolve works, what it achieved, where we think the evidence is weaker, and then our own experiment on DeepMind's released code."],
    [2, "I'll start with the background. Vishruth will walk through the system and the main results, and Pranav will cover follow-up research and our critique. Then all three of us present our extension: what we changed, how we tested it, and what we found."],
    [3, "Here's the basic idea. You give the system a program and a way to measure whether it's good. Gemini proposes a change, an evaluator tests it, and the system uses the results to decide what to try next. Instead of trusting one output from an LLM, it runs a search over many candidate programs. The authors apply this to math problems, matrix multiplication, and some of Google's internal computing systems."],
    [4, "This isn't the first attempt at evolving programs. In genetic programming you generate variations, test them, and keep the better ones, but simple mutations are pretty random. More recent systems like AlphaTensor and AlphaDev found impressive results with specialized setups. AlphaEvolve takes a broader approach: an LLM proposes meaningful code changes, and tests decide which ones survive."],
    [5, "An important predecessor is FunSearch, from 2023. It also paired a language model with an automated evaluator and produced new mathematical constructions, but it was designed around short functions with fast evaluations. AlphaEvolve tries to handle larger programs and more complicated evaluation setups."],
    [6, "This comparison makes the difference clearer. FunSearch evolved one small function against a single score. AlphaEvolve works with more context, makes targeted changes to larger codebases, and can optimize several objectives. The individual ideas aren't all new; the contribution is putting them together into a system that works on harder problems."],
    [7, "That brings us to the problem. An LLM can write a plausible algorithm, but that doesn't tell us whether it's actually better. AlphaEvolve automates the trial and error, with feedback based on measured performance rather than how convincing the code sounds. The big requirement is a trustworthy way to score candidates; without that, the search has no reliable signal."],
    [8, "Why is this useful? In math, you can often verify a construction even if it was hard to discover. In computing systems, a small efficiency gain matters at Google's scale. The paper even reports improvements to code used to train Gemini. With that, Vishruth will explain what happens inside AlphaEvolve and what the experiments show."],
  ]],
  ["Vishruth · Method and results (slides 9–16)", [
    [9, "This diagram shows the main loop. The prompt sampler picks an existing program and adds feedback from earlier attempts. Gemini proposes a code edit, the evaluator runs and scores it, and the result goes into a database that decides what to build on next. Keep the prompt sampler in mind: it's the part we modify later. Gemini proposes candidates, but the evaluator decides what works."],
    [10, "To use AlphaEvolve you need starting code, a task description, and an evaluator. EVOLVE-BLOCK markers restrict which part of the code can change. It doesn't always evolve the final answer: it can evolve code that constructs a solution, or an optimizer that searches for one. That's what happened for matrix multiplication. Gemini's weights stay fixed; only the candidate program improves."],
    [11, "Compared with FunSearch, AlphaEvolve makes targeted diffs instead of rewriting whole programs, puts evaluator feedback and other programs into its prompts, and keeps a population of good candidates. It also uses an evaluation cascade, evolved prompts, and multiple objectives."],
    [12, "The headline result is 4-by-4 matrix multiplication: the best known construction over complex numbers used 49 multiplications, and AlphaEvolve found one with 48. The paper reports improvements on 14 of 54 matrix multiplication targets, matching 38 and falling short on two. One qualification: the 48 result is over complex numbers; the real-valued version came later from another group."],
    [13, "The authors also tried more than 50 open math problems, matching the best known result on about 75 percent and improving it on about 20 percent, for example the 11-dimensional kissing number, from 592 to 593. The gains are small, but they can be checked independently."],
    [14, "At Google, an evolved scheduling heuristic for Borg reportedly recovered about 0.7 percent of fleet-wide compute, and a kernel improvement cut Gemini training time by about 1 percent. That matters at Google's scale, but outsiders can't reproduce these workloads."],
    [15, "These are the ablations from Figure 8. The full system generally performs best, so the components seem to matter. But every variant is AlphaEvolve with something removed. None of them tells us whether the full system beats a simpler alternative, like independent sampling, at the same cost. That's the gap we test in our extension."],
    [16, "My takeaway: the discoveries are compelling, especially the verifiable math. The bigger uncertainty is efficiency. The paper doesn't report total compute, model calls, or run-to-run variation. At publication only a results notebook was public; DeepMind released a minimal implementation much later, which is what made our experiment possible. Pranav will cover what later work says."],
  ]],
  ["Pranav · Follow-ups and critique (slides 17–21)", [
    [17, "After AlphaEvolve was released, other groups started testing similar ideas. OpenEvolve recreated the general approach as open source. ShinkaEvolve explored using a bandit to decide which models to call, and ThetaEvolve investigated adding training updates during the search itself. The slide also highlights later work finding that simpler sampling strategies can be competitive on some tasks. That raises an important question for the original paper: how much of the performance comes from the evolutionary machinery, versus having a strong model, a good prompt, and a reliable evaluator?"],
    [18, "The original paper also wasn't the end of AlphaEvolve. DeepMind and collaborators explored more mathematical problems, including work with Terence Tao, plus applications in theoretical computer science and production systems, and Google expanded access to the technology. So the approach kept being used well beyond the first announcement. Still, a broader set of applications isn't the same as proving it's the best method for every one of them."],
    [19, "The follow-up results add useful context. Mathematicians extended the matrix multiplication construction beyond the original complex-valued result. Other researchers found that simple baselines can sometimes do surprisingly well. And there are examples of evaluator exploitation: evolved programs taking advantage of numerical tolerances or unusual edge cases instead of solving the intended problem. AlphaEvolve optimizes whatever the evaluator measures, so if the evaluator has a loophole, the search can find it. The authors can verify their best examples, but to judge the system as a whole we also need to know how often it fails and how much human help it takes to get a strong result."],
    [20, "There are also clear strengths. The same general system was applied to very different problems, from tensor decompositions to scheduling and kernel optimization. It produces code and mathematical constructions that people can inspect and test, instead of natural-language claims. And the production examples suggest it can find useful optimizations in real systems. To me, one of its strongest ideas is evolving the method for finding a solution, not only the solution itself. That's also why the evaluator matters so much: a better search strategy is only useful if the metric reliably measures success."],
    [21, "Our main criticism is about how the method is evaluated, not whether the discoveries matter. We'd want a fair comparison against simple alternatives with the same budget, more transparency about compute and configuration, and information about how much results vary across independent runs. Those details matter when the improvements are small and the search involves many attempts. A fair baseline could be as simple as sampling many independent candidates and keeping the best, with the same number of evaluations. For our project, we ran exactly that comparison ourselves, together with our own modification, and Srikar will explain what we changed."],
  ]],
  ["Srikar · Our extension: idea and setup (slides 22–23)", [
    [22, "When we read DeepMind's released code, we noticed something simple. Every prompt contains one instruction, like 'suggest a new idea' or 'suggest a crazy idea, make it crazy with a capital C'. The code picks one of five at random, every time, no matter how well each has worked. That's a classic exploration–exploitation problem, so we replaced the coin flip with a UCB1 bandit. Each instruction is an arm. The bandit picks the one with the best average reward plus an exploration bonus, and the reward is 1 if the new program beats the program it was edited from. Nothing else changes. We also added best-of-N, the equal-budget baseline the paper skipped: every call edits the starting program, with no evolution."],
    [23, "We ran all of this on DeepMind's own code, not a reimplementation. The step loop, prompt template, diffs, island database and the bundled circle-packing task are exactly as released: place 28 circles in a unit square to maximize the sum of their radii, with the default budget of 100 LLM calls. To keep it free, we swapped Gemini for Qwen2.5-Coder 7B running on a laptop, and Docker for a local subprocess that uses the official scoring code. We ran three conditions with five seeds each, and logged every one of the 1,500 calls. Vishruth will show what happened."],
  ]],
  ["Vishruth · Our extension: results and analysis (slides 24–25)", [
    [24, "The starting program scores 0.96. On average the bandit finished at 2.19, the official version at 1.97, and best-of-N at 1.71. But with five runs each, the difference isn't statistically significant: the p-value is 0.84. Look at the right panel. The official runs split into two groups: two stalled around 1.3 to 1.4, and two were the best runs of the whole study, above 2.4. All five bandit runs landed between 2.05 and 2.27. So the honest summary is that the bandit was more consistent, not clearly better. Best-of-N was lowest on average, but one of its runs reached 2.41, so the simple baseline is closer than the paper suggests."],
    [25, "Why didn't the bandit learn more? Only about 3 percent of calls produced a better program, so each run gave the bandit between 1 and 10 rewards. That's too few to tell five instructions apart. On the left you can see its choices stayed close to uniform. Within a run it did lean on whatever worked first, but that was a different instruction in different seeds, and on the right the success rates disagree between conditions. So there's no universal best instruction here. Most calls failed before the instruction could matter: 44 percent of edits didn't apply, mostly because the 7B model broke the code's indentation, and over a third crashed. We also found that most evolved programs are random but scored only once, and re-running two of the official runs' best programs dropped their scores by 0.12 to 0.28. Pranav will wrap up."],
  ]],
  ["Pranav · Conclusion (slide 26)", [
    [26, "Overall, we see AlphaEvolve as a strong systems contribution: language models, automated testing and an evolutionary loop together produce real, verifiable discoveries. Our experiment backs up our critique. On the same official code, results varied from 1.29 to 2.52 between runs, best-of-N was competitive, and an idea that sounds clearly better, learning which instruction to give, could not be shown to help with five runs. That's why equal-budget baselines and run-to-run variation belong in the paper. A denser reward, a stronger model and more runs are the obvious next steps. Thanks, and we're happy to take questions."],
  ]],
];

const font = "Arial";
const children = [
  new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun("AlphaEvolve: Final Video Script")] }),
  new Paragraph({ children: [new TextRun({ text: "Paper analysis plus our UCB instruction bandit extension. 27 slides (slide 27 is references, no narration).", italics: true })] }),
];
let words = 0;
const perSpeaker = {};
for (const [title, slides] of S) {
  children.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(title)] }));
  const who = title.split(" ")[0];
  for (const [n, text] of slides) {
    const w = text.split(/\s+/).length;
    words += w;
    perSpeaker[who] = (perSpeaker[who] || 0) + w;
    children.push(new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun(`Slide ${n}`)] }));
    children.push(new Paragraph({ spacing: { after: 160 }, children: [new TextRun(text)] }));
  }
}
const mins = (w) => (w / 145).toFixed(1);
children.splice(2, 0, new Paragraph({ spacing: { after: 240 }, children: [new TextRun({
  text: `About ${words.toLocaleString()} words, roughly ${mins(words)} minutes at 145 words per minute. ` +
    Object.entries(perSpeaker).map(([k, v]) => `${k} ~${mins(v)} min`).join(", ") + ".", italics: true })] }));

const doc = new Document({
  styles: {
    default: { document: { run: { font, size: 23 } } },
    paragraphStyles: [
      { id: "Title", name: "Title", basedOn: "Normal", run: { font, size: 40, bold: true, color: "003057" }, paragraph: { spacing: { before: 0, after: 120 } } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", run: { font, size: 30, bold: true, color: "857437" }, paragraph: { spacing: { before: 360, after: 120 }, keepNext: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", run: { font, size: 24, bold: true, color: "003057" }, paragraph: { spacing: { before: 200, after: 60 }, keepNext: true, outlineLevel: 2 } },
    ],
  },
  sections: [{ properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } }, children }],
});
const out = path.join(__dirname, "..", "deliverables", "AlphaEvolve Final Video Script.docx");
Packer.toBuffer(doc).then((b) => { fs.writeFileSync(out, b); console.log("saved", out, words, "words", perSpeaker); });
