# TakeMeter — Planning

A classifier for **discourse quality in online fitness communities**: given a
comment that makes a claim, predict what *kind of reasoning* backs it up.

---

## 1. Community

**Community:** Online fitness discussion — comment sections of educational
fitness YouTube channels (e.g. Jeff Nippard, Renaissance Periodization) and
fitness subreddits (r/naturalbodybuilding, r/Fitness).

**Why this community:** Fitness has a real, *self-aware* divide between
**evidence-based** discourse and what members themselves call **"bro-science"** —
confident claims passed down as gym lore with no support. Members actively argue
about this boundary, so it's a distinction regulars genuinely recognize, not one
I invented.

**Why it's a good classification fit:** The discourse is varied in quality and
text-heavy. The same question ("does rest time matter?") produces a cited
meta-analysis, a personal story, and a confident myth — three observably
different kinds of post. That variance is exactly what makes the task non-trivial
and the labels meaningful. Volume is also not a problem: these communities
generate thousands of comments, so reaching 200 labeled examples is easy.

**What I measure:** the **type of reasoning** a post uses — NOT whether the
advice is correct. Correctness is an expert/subjective judgment two annotators
would disagree on; reasoning *type* is observable from the text itself.

---

## 2. Labels (3)

All three labels form a single **discourse-quality gradient**: sourced reasoning
→ personal experience → unsupported assertion. Posts that make no claim (pure
questions, hype, "🔥 first", off-topic) are **out of scope** and filtered out
during collection — they never enter the CSV. Every row in the final dataset
gets exactly one of these three labels.

| label | one-sentence definition |
|---|---|
| `evidence_based` | The post supports its claim with a study, a physiological mechanism, or specific numbers/programming logic that would still hold up if the opinion framing were removed. |
| `anecdote` | The post supports a point with personal experience, scoped to the poster, with no general mechanism. |
| `unsupported_claim` | A confident, generalized claim stated as fact with no evidence, source, or mechanism (the community's "bro-science"). |

> **Naming note:** I use `unsupported_claim` rather than the colloquial
> "bro_science." Same concept, but a neutral, form-describing name keeps
> annotation and the model focused on the *observable* feature (confident +
> generalized + no evidence) instead of a verdict on whether the post is "dumb,"
> which reduces annotator bias.

### Examples

**`evidence_based`**
1. "A Schoenfeld meta-analysis found hypertrophy is similar across 5–30 reps as long as you train near failure, so pick the range you recover from."
2. "Progressive overload works because muscle adapts to tension over time; add 2.5–5 lbs once you hit your top rep target."
Study citation

A 2021 meta-analysis in Sports Medicine found no significant difference in fat loss between fasted and fed cardio when total calories and protein were matched, so timing matters less than overall intake.

Physiological mechanism

Zone 2 cardio mainly improves mitochondrial density and fat oxidation because you stay below the lactate threshold, so you can sustain the effort long enough for those adaptations to happen.

Specific numbers / programming logic

If you're eating ~2,400 kcal/day to cut, a 500 kcal daily deficit puts you at about 1 lb/week loss — that's basic energy balance, not something cardio alone has to "burn off."

Mechanism + practical logic

Progressive overload works because muscle adapts to repeated tension; once you hit 12 reps at 135 on bench, bumping to 140 is the next logical stimulus, not switching programs every week.

Research + numbers

Schoenfeld's work on hypertrophy shows similar muscle growth across roughly 5–30 reps per set if sets are taken near failure, so pick a rep range you can recover from and progress in.

**`anecdote`**
1. "I ran 5/3/1 for a year and my squat went from 225 to 315 — can't recommend it enough."
2. "Cutting dairy cleared up my bloating, personally."

**`unsupported_claim`**
1. "Squatting below parallel destroys your knees, everyone knows this."
2. "You have to eat every 2 hours or you'll go catabolic."

---

## 3. Hard edge cases

**Edge case A — `anecdote` vs `unsupported_claim`:**
> "I cut my rest periods to 30 seconds and my bench shot up — short rest forces
> more growth."

Personal result (anecdote) *and* a general rule (unsupported claim).
**Decision rule:** if the post stays *scoped to the poster's own result*, label
`anecdote`; if it *generalizes the result into a rule for everyone* ("short rest
forces growth"), label `unsupported_claim`. The operative claim here is the
generalization → **`unsupported_claim`**.

**Edge case B — `evidence_based` vs `unsupported_claim`:**
A post may cite a stat decoratively without actually reasoning from it
("squats are bad, 80% of lifters get hurt").
**Decision rule:** strip the opinion framing. If specific, verifiable support
remains (a real mechanism, source, or number that supports the claim), label
`evidence_based`; if the "evidence" is vague, cherry-picked, or decorative,
label `unsupported_claim`.

**How I handle them during annotation:** apply the two rules above consistently,
and keep a short running notes file of any *new* ambiguous patterns plus the rule
I chose, so identical cases get the same label every time.

---

## 4. Data collection plan

**Source:** Primarily YouTube comments via the YouTube Data API v3 (scrape-
friendly, no blocking), pulled from several *educational* fitness videos so the
class mix is balanced; Reddit threads as a backup for longer, self-contained text.

**Filtering (scope):** Only posts that **make a claim** are kept. 
- Drops pure questions, hype/progress posts ("Down 30 lbs, first abs! 💪"),
- Drops off-topic/spam before they reach the CSV.
- Drops comments showing appreciation to authors
- Drops reaction comments
- Drops agreement/disagreement comments replying to other comments
- Drops adverisement related comments
-  Keeps borderline-but-classifiable posts and resolve them with the Section 3 rules, so the model still learns the hard cases (Avoid
cherry-picking only the easy, obvious examples).

**Target counts:** ~200 total, aiming for a roughly balanced split —
~65 per label as a goal, and a hard floor of **≥40 per label** so no class is
starved. (Perfect balance isn't required, but no label should dominate >50%.)

**If a label is underrepresented after 200:** `evidence_based` is the likely
shortfall (rarer than myths/anecdotes). Mitigation, in order: (1) scrape
study-breakdown / form-check videos that naturally produce more of that class;
(2) pull from a science-focused subreddit; (3) if still thin, accept the
imbalance and explicitly report per-class metrics + use a stratified train/test
split so the small class is represented in evaluation.




---

## 5. Evaluation metrics

Accuracy alone is **not** enough because my classes may be imbalanced — if
`unsupported_claim` is 50% of the data, a model that always guesses it scores 50%
accuracy while being useless at the class I most care about (`evidence_based`).
So I'll use:

- **Per-class precision, recall, and F1** — the core metric. Tells me, for each
  label, how often the model is right when it predicts it (precision) and how
  much of that class it catches (recall). This is what reveals whether the model
  actually learned the hard distinctions.
- **Macro-averaged F1** — averages F1 across the three classes equally, so a rare
  class counts as much as a common one. This is my **headline single number**
  because it can't be gamed by the majority class.
- **Confusion matrix** — shows *which* labels get mixed up. I specifically expect
  `anecdote` ↔ `unsupported_claim` confusion (Edge case A), and the matrix tells
  me whether my decision rules are working or whether that boundary is still
  fuzzy.
- **Overall accuracy** — reported for context, but not the primary criterion.

**Why these for this task:** the project's whole point is distinguishing
*quality of reasoning*, and the valuable, rare class (`evidence_based`) is the
one a single accuracy number would hide. Macro-F1 + per-class breakdown + the
confusion matrix together tell me whether the model learned the gradient or just
the base rates.

---

## 6. Definition of success

**"Good enough" target (specific, checkable):**
- **Macro-F1 ≥ 0.70** on a held-out test set.
- **No single class with F1 < 0.60** — every label must be usable, not just the
  majority one.
- **Recall on `evidence_based` ≥ 0.65** — this is the class a real tool would
  exist to surface ("show me the well-supported takes"), so missing it is the
  costliest error.

**What "genuinely useful for deployment" looks like:** a community tool that
auto-flags or ranks comments by reasoning type (e.g. "highlight evidence-based
answers") would be helpful if it's right clearly more often than a coin flip on
the class people care about. I'd want **macro-F1 ≥ 0.80** and `evidence_based`
precision high enough that flagged "evidence-based" comments are trustworthy
(few false positives), since a tool that mislabels myths as evidence is worse
than no tool. For *this lab*, ≥ 0.70 macro-F1 with no class below 0.60 is my
accept threshold.

**Are these criteria objective?** Yes — each is a numeric threshold on a
held-out test set, so at the end I can read the classification report and the
confusion matrix and state plainly whether each bar was cleared.

---

## 7. AI tool plan

This project has no code to generate, so AI tools help at three specific points
in the data/eval workflow. Anything an AI touches is disclosed in my AI usage
section.

### 7.1 Label stress testing (before annotation)
**Use:** I will give an AI my three label definitions along with the Section 3 edge
cases and ask it to generate **5 to 10 posts that deliberately sit on the boundary**
between two labels. The hardest pairs are `anecdote` ↔ `unsupported_claim` and
`evidence_based` ↔ `unsupported_claim`.
**What I do with the output:** I try to classify each generated post using only my
written definitions. When I *can't* assign one cleanly, that tells me my definitions
are too loose. At that point I tighten the definition or add a decision rule **now**,
before annotating 200 real examples. These synthetic posts are not training data
because they are not real community text. I use them only to pressure test the
taxonomy.

### 7.2 Annotation assistance (pre labeling)
**Decision: yes, with human review.** I will use an LLM (the **Groq** model already
in the notebook prompt, for consistency with the classifier) to suggest an initial
label for each collected comment before I review it myself. I never accept that
suggestion blindly. I read every comment and confirm or correct the label.
**Tracking for disclosure:** During annotation, the CSV gets two extra columns:
`ai_prelabel` (the model's suggestion) and `final_label` (my reviewed answer).
The `label` column equals `final_label`. This lets me report exactly how many labels
the AI suggested and what fraction I overrode, which is an honest measure of how
much I relied on it. I will drop the helper columns before training if the notebook
expects a clean `text,label` CSV, but I will keep a copy with them for the AI usage
write up.

### 7.3 Failure analysis (after evaluation)
**Use:** I will export the list of **misclassified test examples** (text, true label,
predicted label) and give it to an AI tool. I will ask it to **cluster the errors and
name patterns**, such as anecdotes with strong numbers getting misread as
evidence_based, or the model missing short comments entirely.
**What I look for:** Systematic confusions that match (or contradict) what the
confusion matrix shows, plus any class where errors share a cause.
**How I verify:** I treat the AI's patterns as *hypotheses only*. For each claimed
pattern I go back to the actual misclassified rows and check whether it holds on the
real examples before writing it into my evaluation. The AI proposes; the data
confirms. I discard any pattern I cannot verify on the real errors.

---

## 8. Annotation log (Milestone 2)

**Collection method:** YouTube comments from educational fitness channels (primary)
via `scripts/collect_youtube.py` and the YouTube Data API v3; Reddit comments from
r/Fitness, r/naturalbodybuilding, r/weightroom, and r/bodybuilding (secondary via
`scripts/collect_comments.py` if more examples are needed). Public posts only.

**CSV file:** `labeled_dataset.csv` in the repo root. Columns: `text`, `label`,
`notes` (required minimum). Optional helper columns during annotation: `source`,
`thread_title`, `ai_prelabel`, `final_label`. The notebook splits train/val/test
automatically (70% / 15% / 15%); do not pre split.

**Labeling process:** Every row gets one of `evidence_based`, `anecdote`, or
`unsupported_claim`. Non claim posts are dropped before they enter the CSV.
Groq pre labels via `scripts/prelabel.py`; I read every comment and set `final_label`.
The `label` column equals my reviewed answer.

**Target distribution:** ~65 per label; hard floor ≥40 per label; no single label
above 70% of the dataset.

### Difficult cases (fill in during annotation)

Document at least 3 real examples that gave genuine pause. For each: the post text,
which labels it could belong to, the decision rule applied, and the final label.

**Difficult case#1**
  - **Text:**
  "It gets easier. Every day it gets a little easier. But you gotta do it every day. That’s the hard part. But it does get easier" I hated doing cardio, until one day i started jogging, and then i wondered what have i been doing my entire life. My cardiovascular capacity improved immensely, but what i love more than anything else is the ability of jogging to be an instant mood regulator. Just 15min in and the mind relaxes, your mind recollects thoughts, and afterwards you feel a bit happier and a bit better. And the night you sleep better. Plus, i love running in the nature, looking at the grass around me, watching the sunset as i keep running. I realized cardio has effects that are maybe essential to a human being, and i would recommend not doing cardio in a gym, especially if you hate it. Or you think you do. Oh and also, it's always gonna suck at first. Don't worry
  - **Could be:** anecdote vs unsupported_claim
  - **Decision rule used:**
  The backbone is a personal journey, fully scoped to the poster — "I hated doing cardio, until one day i started jogging," "My cardiovascular capacity improved immensely," "what i love more than anything." The point he's making (cardio is worth it, especially for mood) is supported by his own experience, which is the definition of anecdote.
  Why it's hard (the Edge Case A tension): It does drift into generalized language — "you feel a bit happier," "the night you sleep better," "cardio has effects that are maybe essential to a human being," and a recommendation ("i would recommend not doing cardio in a gym"). That's personal experience plus general statements, which is exactly the anecdote ↔ unsupported_claim boundary.
  Here there's no hard factual claim being asserted for everyone; it's one person describing what cardio did for them and gently suggesting others try it. Operative content = personal experience → anecdote.
  - **Final label:**
  anecdote


**Difficult case#2**
  - **Text:**
  "From my personal experience. Combining a mile and a half run with strength training is one of the most powerful fat loss combos. I only do cardio 2-3 days a week. 5 days total of strength training."
  - **Could be:**
  anecdote — Would fit better if it stayed on your outcome, e.g. "I ran 1.5 miles plus lifted and lost 15 lbs." 

  - **Decision rule used:**
  Opens with personal experience but generalizes into a fat-loss rule; schedule details are personal, main claim is not. Here the takeaway is a universal recommendation, which matches Edge case A rule: personal framing + general rule → unsupported_claim. 

  - **Final label:**
  unsupported_claim




**Difficult case #3**
  - **Text**
  "To burn 10,000 calories in a day, you would need to do the equivalent of 2-3 marathons, depending on your weight."

  - **Could be:** evidence_based vs unsupported_claim
  - **Decision rule used:**
  Strip the casual tone and the core claim still stands as energy-expenditure logic. This is similar to  planning example about progressive overload with rep targets and weight increments, even without citing a paper.


  - **Final label:**
    evidence_based



**Difficult Case #4**
  - **Text:**
  "Very well said. Cardio can be very demotivating at first, especially when you get tired after jogging for just 2-3 minutes as I did. However if you stick through it, it does get much easier to establish those good feeling relations with cardio."
  - **Could be:** anecdote vs unsupported_claim
  - **Decision rule used:**
 Apply  Edge Case A rule — personal framing + a generalized rule → the operative claim is the generalization. The "as I did" is a tiny aside; the actual takeaway ("if you stick through it, it gets easier for everyone") is stated as a general truth, not scoped to his own outcome. He never says "it got easier for me" — he says it generally. No mechanism, no numbers. That's the unsupported-generalization pattern.

- **Final label**
unsupported_claim


**Difficult Case #5**
  - **Text:**
  "@Pink Crab Hands I think you have it with your second take. If you just keep cutting calories to increase your deficit, you are decreasing your food and therefore micronutrients. If you increase cardio (ideally along with calories when needed), you can consume a little more food and micronutrients along with that. His argument isn't just regarding these nutrients for general health, but also for downstream hormone production. He's a lot smarter than me, so I suggest looking for his cutting/cardio videos to get it straight from him. I just thought this was an interesting take that I haven't heard often. I would love to hear Jeff's thoughts!"
  - **Could be:** evidence_based vs unsupported_claim
  - **Decision rule used:**
  Apply Edge Case B (strip the framing and see what support remains). It leans on authority ("his argument," "he's a lot smarter than me, look at his videos"), which pulls toward unsupported_claim. But the core isn't a bald assertion — it's a causal chain: cutting calories lowers food intake -> fewer micronutrients; adding cardio lets you eat a little more while keeping the deficit -> more micronutrients; micronutrients feed downstream hormone production. That mechanism still holds up after the opinion framing is removed, which is the evidence_based test. The authority reference is decoration, not the substance.
  - **Final label:**
  evidence_based

  - **Note:** part of a 3-comment cluster making the same diet-vs-cardio micronutrient argument; all three labeled evidence_based for consistency. If this is ever reclassified, the whole cluster should move together.


**Difficult Case #6**
  - **Text:**
  "Aside from diet (which is the most important), you can increase your calorie expenditure by exercise and being cold. It's incredibly easy for me to lose weight in the winter because I don't use heating. Cold showers and swimming also help. Going on a high protein low carb diet works for me. Keto gives me headaches; while it improves focus, it affects my athletic performance. Make sure you get enough sleep and minimize stress. Lack of sleep and stress hormones lead your body to hold on to more fat stores."
  - **Could be:** evidence_based vs anecdote
  - **Decision rule used:**
  This comment braids two modes together: genuine physiological mechanisms (cold thermogenesis raising calorie expenditure; cortisol/lack-of-sleep driving fat retention) AND personal experience ("it's easy for me to lose weight in winter," "keto gives me headaches," "works for me"). The deciding question is which is operative. Rule adopted: when a comment contains BOTH a genuine, correctly-invoked physiological mechanism AND personal experience, the mechanism wins -> evidence_based (the personal experience illustrates rather than replaces the reasoning). This matches how the cold-bath (#6 in dataset) and thermic-effect-of-food (#24) comments were handled, so they stay consistent. If the rule were flipped to "personal framing wins," this and those would all move to anecdote together.
  - **Final label:**
  evidence_based




### Label distribution (fill in after labeling)

| label | count | % |
|---|---:|---:|
| evidence_based | 46 | 22.2% |
| anecdote | 97 | 46.9% |
| unsupported_claim | 64 | 30.9% |
| **Total** | 207 | 100% |

Final dataset file: `V4_Labeled_Data.csv` (207 rows, all in-scope, single CSV, not pre-split).
Largest class is `anecdote` at 46.9% — well under the 70% imbalance threshold. `evidence_based`
cleared the ≥40 hard floor (46) after targeted collection from study/myth-busting videos.

---

## 9. AI usage disclosure

**Where AI was used in this milestone:**

- **Pre-labeling (with full human review).** Unlabeled comments were pre-labeled by an LLM
  (Groq `llama-3.3-70b-versatile`) via `scripts/prelabel.py`, given the three label
  definitions and edge-case rules from this document. The model's suggestion was stored in an
  `ai_prelabel` column. **I reviewed and set the `final_label` on every single row myself** —
  the `label` column equals my reviewed answer, never the raw suggestion.
- **How much I overrode the AI.** The model systematically over-predicted `evidence_based`
  (e.g. it tagged a RuneScape joke and plain appreciation comments as evidence_based) and could
  not reliably tell `anecdote` from `unsupported_claim` on the Edge Case A boundary
  (personal result vs. generalized rule). I corrected a large share of suggestions and
  reclassified many comments as `out_of_scope` (jokes, reactions, appreciation, spam) that the
  filters/model had kept. Out-of-scope rows were dropped from the final dataset.
- **Candidate harvesting.** `scripts/collect_evidence_candidates.py` used the same LLM to surface
  *likely* `evidence_based` comments from study/myth-busting videos so I didn't have to read
  every comment to find the rare class. These were treated as candidates only — I confirmed or
  rejected each one against the rubric before it entered the dataset.
- **Collection.** Comments were pulled from public YouTube videos via the YouTube Data API v3
  (`scripts/collect_youtube.py`) and public Reddit JSON (`scripts/collect_comments.py`). Public
  posts only.

**Bottom line:** AI accelerated annotation but did not decide any final label. Every label in
`V4_Labeled_Data.csv` was read and confirmed by me, and the difficult cases above document the
decision rules I applied where the AI (or I) initially hesitated.
