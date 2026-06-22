# TakeMeter — Classifying Reasoning Quality in Online Fitness Discourse

TakeMeter is a text classifier that labels comments from online fitness communities by the
**type of reasoning** they use to support a claim — *not* by whether the advice is correct. It
distinguishes the self-aware divide fitness communities themselves recognize between
evidence-based discourse and "bro-science."

> Working notes, full label definitions, edge-case rules, and annotation decisions live in
> [`planning.md`](planning.md). This README is the standalone final report.

---

## Demo Link
https://imgur.com/khuK7n9

---

## 1. The task

**Community:** Educational fitness YouTube comment sections (Jeff Nippard, etc.) and fitness
subreddits (r/Fitness, r/AdvancedFitness, r/naturalbodybuilding).

**Goal:** Given a comment that makes a claim, predict *what kind of reasoning backs it up*.

**Labels (3):**

| label | definition |
|---|---|
| `evidence_based` | Supports its claim with a study, a physiological mechanism, or specific numbers/programming logic that would still hold up if the opinion framing were removed. |
| `anecdote` | Supports a point with personal experience scoped to the poster, with no general mechanism. |
| `unsupported_claim` | A confident, generalized claim stated as fact with no evidence, source, or mechanism (the community's "bro-science"). |

**Two examples per label:**

- `evidence_based`
  1. *"A 2021 meta-analysis found no significant difference in fat loss between fasted and fed cardio when total calories and protein were matched, so timing matters less than overall intake."*
  2. *"Progressive overload works because muscle adapts to tension over time; add 2.5–5 lbs once you hit your top rep target."*
- `anecdote`
  1. *"I ran 5/3/1 for a year and my squat went from 225 to 315 — can't recommend it enough."*
  2. *"Cutting dairy cleared up my bloating, personally."*
- `unsupported_claim`
  1. *"Squatting below parallel destroys your knees, everyone knows this."*
  2. *"You have to eat every 2 hours or you'll go catabolic."*

**Why this community:** Fitness has a real, *self-aware* divide between evidence-based discourse
and what members themselves call "bro-science." The same question ("does rest time matter?")
produces a cited meta-analysis, a personal story, and a confident myth — three observably
different kinds of post. That variance is exactly what makes the classification task non-trivial
and the labels meaningful, and these communities generate thousands of comments, so reaching 200+
labeled examples is feasible.

Non-claim posts (jokes, reactions, appreciation, spam) are **out of scope** and were filtered
out during collection. Two decision rules resolve the hardest boundaries (full detail in
`planning.md`):
- **Edge Case A** — a personal result *generalized into a rule for everyone* → `unsupported_claim`, not `anecdote`.
- **Edge Case B** — "evidence" that is vague, cherry-picked, or decorative → `unsupported_claim`, not `evidence_based`.

---

## 2. Dataset

- **Final dataset:** [`V4_clean_for_notebook.csv`](V4_clean_for_notebook.csv) — **207 labeled, in-scope comments**, single CSV, not pre-split (the notebook does a stratified 70/15/15 split).
- **Collection:** Public YouTube comments via the YouTube Data API v3 (`scripts/collect_youtube.py`) and public Reddit JSON (`scripts/collect_comments.py`). Out-of-scope comments (jokes, spam, appreciation) were dropped before labeling.
- **Label distribution:**

| label | count | % |
|---|---:|---:|
| anecdote | 97 | 46.9% |
| unsupported_claim | 64 | 30.9% |
| evidence_based | 46 | 22.2% |
| **Total** | **207** | 100% |

Largest class (anecdote, 47%) is well under the 70% imbalance threshold. `evidence_based` is the
rare class; it required targeted collection from study/myth-busting videos to reach a usable count.

**Split sizes:** Train 144 / Validation 31 / Test 32 (stratified, so the rare class appears in
every split: test set = 15 anecdote / 10 unsupported_claim / 7 evidence_based).

**Labeling process:** Each comment was pre-labeled by a Groq LLM given my label definitions and
edge-case rules, then **I reviewed and set the final label on every row myself** (the AI suggestion
was never accepted blindly — see §8). Out-of-scope comments were dropped before the dataset was
finalized.

**Three difficult-to-label examples** (full set of 6 in `planning.md`):

1. **"It gets easier... I hated doing cardio until I started jogging... cardio has effects maybe essential to a human being, and I would recommend not doing cardio in a gym."**
   - *Could be:* anecdote vs unsupported_claim. *Decision:* The backbone is a personal journey scoped to the poster; the generalizations are hedged ("maybe," "I would recommend") and ride on top of personal experience, with no confident universal rule asserted. → **`anecdote`**.
2. **"From my personal experience. Combining a mile and a half run with strength training is one of the most powerful fat loss combos."**
   - *Could be:* anecdote vs unsupported_claim. *Decision:* Edge Case A — opens with personal framing but the operative claim is a universal rule ("most powerful fat loss combo"). The generalization governs. → **`unsupported_claim`**.
3. **"To burn 10,000 calories in a day, you would need to do the equivalent of 2-3 marathons, depending on your weight."**
   - *Could be:* evidence_based vs unsupported_claim. *Decision:* Edge Case B — strip the casual tone and concrete energy-expenditure logic with numbers remains, which holds up on its own. → **`evidence_based`**.

---

## 3. Evaluation Report

Two models were evaluated on the **same held-out 32-example test set**:
1. **Zero-shot baseline** — Groq LLM prompted with the label definitions + decision rules (no training).
2. **Fine-tuned model** — `distilbert-base-uncased` fine-tuned on the 144 training examples.

### Baseline description (prompt + how results were collected)

The baseline is a **zero-shot** classifier: the test comments were sent one at a time to a Groq
LLM (temperature 0) with a system prompt containing the three label definitions, the two
decision rules, one example per label, and an instruction to **output only the label name** (so
the notebook's parser could read it). Results were collected by classifying all 32 test
comments, mapping each returned label string to its id, and computing accuracy + a classification
report; 32/32 responses parsed cleanly. Abridged prompt:

```
You are classifying comments from an online fitness community by the TYPE OF REASONING
they use to support a claim — NOT whether the advice is correct. Assign exactly one of:

evidence_based: supports a claim with a study, physiological mechanism, or specific
  numbers/programming logic that holds up if the opinion framing is removed.
anecdote: supports a point with personal experience scoped to the poster, no mechanism.
unsupported_claim: a confident, generalized claim stated as fact with no evidence.

Rules: (A) a personal result generalized into a rule for everyone -> unsupported_claim.
(B) vague/decorative "evidence" -> unsupported_claim. Do not judge correctness.

Respond with ONLY the label name. Valid labels: evidence_based, anecdote, unsupported_claim
```

### Overall accuracy

| Model | Accuracy |
|---|---:|
| Zero-shot baseline (Groq) | **0.938** |
| Fine-tuned DistilBERT | **0.812** |
| Difference | **−0.125** |

The fine-tuned model **underperforms the baseline** — see the investigation in §4.

### Per-class metrics

**Zero-shot baseline:**

| label | precision | recall | f1 | support |
|---|---:|---:|---:|---:|
| anecdote | 0.94 | 1.00 | 0.97 | 15 |
| unsupported_claim | 0.90 | 0.90 | 0.90 | 10 |
| evidence_based | 1.00 | 0.86 | 0.92 | 7 |
| **macro avg** | 0.95 | 0.92 | **0.93** | 32 |

**Fine-tuned DistilBERT:**

| label | precision | recall | f1 | support |
|---|---:|---:|---:|---:|
| anecdote | 0.93 | 0.87 | 0.90 | 15 |
| unsupported_claim | 0.67 | 0.80 | 0.73 | 10 |
| evidence_based | 0.83 | 0.71 | 0.77 | 7 |
| **macro avg** | 0.81 | 0.79 | **0.80** | 32 |

### Confusion matrix — Fine-tuned model (test set)

Rows = true label, columns = predicted label.

| True ↓ / Pred → | unsupported_claim | evidence_based | anecdote |
|---|---:|---:|---:|
| **unsupported_claim** | **8** | 1 | 1 |
| **evidence_based** | 2 | **5** | 0 |
| **anecdote** | 2 | 0 | **13** |

![Fine-Tuned Model — Confusion Matrix (Test Set)](confusion_matrix.png)

The diagonal (8, 5, 13 = 26 correct) confirms the model predicts all three classes — it did not
collapse to the majority class. Every off-diagonal error touches `unsupported_claim`.

### Pattern analysis (AI-assisted, then verified)

I pasted all 6 misclassified examples into an AI assistant (Claude) and asked it to surface common
themes. It proposed: (1) the model **over-predicts `unsupported_claim`**, (2) the
**`evidence_based` ↔ `unsupported_claim`** boundary is the weakest, and (3) errors correlate with
**confident/absolute phrasing** and with **first-person openers wrapping general claims**.

I verified each by re-reading the six errors:
- **Confirmed:** 4 of 6 errors are predictions of `unsupported_claim` when the truth was something
  else — the over-prediction pattern holds.
- **Confirmed:** 3 of 6 errors are on the evidence_based↔unsupported_claim boundary; the model's
  confidence on these was low (0.42–0.44), so it was genuinely unsure.
- **Corrected/discarded:** I checked the "short post" hypothesis the tool also floated and
  **discarded it** — the misclassified posts are not noticeably shorter than the correct ones
  (several errors are long, e.g. the "There is only one way to lose fat..." comment), so length
  is not the driver. The driver is surface phrasing, not length.

| direction of confusion | count |
|---|---:|
| predicted `unsupported_claim`, was something else | 4 |
| evidence_based ↔ unsupported_claim | 3 |
| anecdote ↔ unsupported_claim (Edge Case A) | 2 |

### Three failures analyzed in depth

**Error 1 — "personal experience" framing beats the generalized rule**
- **Text:** *"From my personal experience. Combining a mile and a half run with strength training is one of the most powerful fat loss combos. I only do cardio 2-3 days a week. 5 days total of strength training."*
- **True:** `unsupported_claim` → **Predicted:** `anecdote` (confidence **0.78** — the most confident error)
- **Analysis:** This is my documented Difficult Case #2. By Edge Case A, the operative claim is the *generalization* ("one of the most powerful fat loss combos" — a rule for everyone), so it is `unsupported_claim` despite the personal opener. The model anchored on the lexical cue **"From my personal experience"** and first-person details and called it `anecdote`. **This is a boundary problem, not a labeling problem** — I labeled this consistently (and documented it), but the model learned the *first-person → anecdote* shortcut rather than the deeper rule. **Fix:** more training examples that show first-person framing wrapping a universal claim, so the model can't rely on the lexical shortcut.

**Error 2 — quantitative reasoning not recognized as evidence**
- **Text:** *"To burn 10,000 calories in a day, you would need to do the equivalent of 2-3 marathons, depending on your weight."*
- **True:** `evidence_based` → **Predicted:** `unsupported_claim` (confidence **0.43** — very unsure)
- **Analysis:** My documented Difficult Case #3. It is `evidence_based` because it reasons from energy-expenditure logic with concrete numbers that survive stripping the casual framing. The model missed the quantitative reasoning. **This is a data-distribution problem:** `evidence_based` is the smallest class (32 training examples), and numeric-reasoning comments are a minority even within it, so the model never saw enough "numbers used as real reasoning" to learn the feature. **Fix:** more `evidence_based` examples, specifically ones whose support is numbers/math rather than cited studies.

**Error 3 — confident principle misread as bro-science**
- **Text:** *"There is only one way to lose fat and it's to reduce the energy you consume by eating less, cardio will decrease the amount of wasted energy but ... I wouldn't use it to solely [burn fat]..."*
- **True:** `evidence_based` → **Predicted:** `unsupported_claim` (confidence **0.42** — very unsure)
- **Analysis:** This reasons correctly from the calorie-deficit principle, so it is `evidence_based`. But the confident-absolute phrasing ("There is **only one way**...") is exactly the *surface pattern* of bro-science ("everyone knows", "you have to"). The model keyed on tone rather than the sound mechanism underneath. **This is the boundary itself being hard:** confident tone genuinely co-occurs with both careful reasoning and empty assertion. **Fix:** a tighter contrast set — pairs of confident-toned comments where one reasons from a mechanism and one doesn't — so the model learns tone is not the signal.

### Sample Classifications

Posts run through the fine-tuned model with predicted label and confidence:

| # | text (truncated) | predicted | confidence | correct? |
|---|---|---|---:|:--:|
| 1 | "To burn 10,000 calories in a day, you would need 2-3 marathons..." | unsupported_claim | 0.43 | ✗ (true: evidence_based) |
| 2 | "From my personal experience. Combining a mile and a half run with strength training is one of the most powerful fat loss combos..." | anecdote | 0.78 | ✗ (true: unsupported_claim) |
| 3 | "Yeah this was my trick too! You can take fibre supplements but that isn't necessary imo, just focus on bulky foods that fill you up" | unsupported_claim | 0.65 | ✗ (true: anecdote) |
| 4 | "Totally agree. Since I switched paved running to trails it's almost like meditation but in motion. I run 5-6 times long distances because it is relaxing (I don't need to lose weight)..." | anecdote | 0.84 | ✓ |
| 5 | "::Deep breath:: you cannot spot burn fat. I repeat, you cannot spot burn fat. Also, be in a calorie deficit..." | evidence_based | 0.64 | ✓ |

**Why a correct prediction is reasonable (row 4):** The trails-running comment is entirely
first-person — *I* switched to trails, *I* run 5–6 times, *I* find it relaxing — with no study
cited and no universal rule asserted. That is the textbook `anecdote` pattern, and the model's
**0.84** confidence fits: first-person + personal routine/outcome is the lexical signal it learned
most reliably.

**Why row 5 is also reasonable:** Spot-reduction is rejected and a calorie deficit is invoked — the
comment reasons from established physiology/energy-balance logic, not gym lore. The model correctly
predicts `evidence_based` at **0.64** (moderate confidence), which matches a harder class where it
was less certain than on clear personal-story anecdotes.

---

## 4. Why the fine-tuned model underperformed (investigation)

The fine-tuned model scored **lower than the baseline on every class**, which the spec flags as a
signal to investigate. I checked the three usual causes:

- **Label leakage? No.** Leakage *inflates* scores; this model scored *lower*. Ruled out.
- **Class imbalance? Present but handled.** Anecdote is 47% (under 70%), and the model predicts all
  three classes (it does not collapse to the majority). The earlier 3-epoch run *did* collapse to
  all-`anecdote` (accuracy 0.47), but that was undertraining, since fixed.
- **Training bug? No.** The loss curve was healthy: training loss fell 1.02 → 0.003, validation loss
  bottomed around epoch 5 (~0.60), and `load_best_model_at_end` retained the best checkpoint.

**Conclusion:** the gap is explained by **task difficulty for a small model**. The zero-shot LLM
had the decision rules written directly into its prompt and could *follow* them; DistilBERT had to
*infer* them from 144 examples and learned only the surface lexical patterns. This was the exact
outcome predicted in [`baseline_results.md`](baseline_results.md) before training.

---

## 5. Reflection — intended vs. captured

I intended the model to capture **reasoning type** — *how* a claim is supported. What it actually
learned is a set of **lexical proxies** for each class:

- **Overfit to:** first-person phrasing → `anecdote`; confident absolutes ("only", "everyone",
  "you have to") → `unsupported_claim`; science vocabulary → `evidence_based`. These proxies are
  right *most* of the time, which is why accuracy is a respectable 0.81.
- **Missed:** the two decision rules that define the hard cases. It cannot tell a personal result
  *reported* (anecdote) from a personal result *generalized into a rule* (unsupported_claim), and
  it cannot tell *numbers/mechanisms used as reasoning* (evidence_based) from *confident assertion*
  (unsupported_claim). Those are precisely the distinctions that make the task interesting, and
  they are the ones a 66M-parameter model trained on 144 examples could not internalize.

The gap between my label definitions and the model's decision boundary is therefore concentrated
exactly where I knew annotation was hard — the model's failures map one-to-one onto my documented
edge cases. The labels are consistent; the boundary is genuinely subtle and under-resourced in
training data.

---

## 6. Spec reflection

- **One way the spec helped:** It required running a **baseline before fine-tuning** and setting a
  "good enough" target in advance. Without the 0.938 baseline, my fine-tuned model's 0.812 would
  have looked like a success. The baseline gave that number meaning and turned "my model works"
  into the far more useful finding "my small model does *not* beat a prompted LLM, and here is
  exactly why."
- **One way my implementation diverged:** The spec suggested manual collection (~1–2 hours,
  copy-paste) and warned against letting collection "become a coding project." I diverged by
  writing scraping scripts (YouTube API + Reddit JSON) and using an LLM to pre-label candidates.
  The spec permits scraping, but I leaned harder into tooling than recommended — partly to reach a
  balanced `evidence_based` count, which is rare and hard to find by hand. The tradeoff: I stayed
  less "close to the data" during collection, which I compensated for by manually reviewing and
  correcting **every** label afterward.

---

## 7. Fine-tuning approach

**Base model:** `distilbert-base-uncased` (66M params) with a sequence-classification head
(3 output labels), fine-tuned on **Google Colab (T4 GPU)** using the HuggingFace `Trainer`.

**Training setup:** batch size 16, weight decay 0.01, 50 warmup steps, max sequence length 256,
`eval_strategy="epoch"` with `load_best_model_at_end=True` and `metric_for_best_model="accuracy"`
(so the best-validation-accuracy checkpoint is kept). Stratified 70/15/15 split.

### Hyperparameter decision

**Changed `num_train_epochs` 3 → 20 and `learning_rate` 2e-5 → 5e-5.**

At the defaults (3 epochs, 2e-5) the model **underfit and collapsed to the majority class** —
predicting `anecdote` for all 32 test examples (accuracy 0.47), with validation loss stuck near
1.04 (the ~1.099 random-guess level for 3 classes) and still decreasing at epoch 3. With more
epochs and a higher learning rate, the model converged around **epochs 4–7** (val accuracy ~0.77,
val loss minimized ~0.60). Beyond ~8 epochs it overfit (train loss → 0.003, val loss rising to
1.30), but `load_best_model_at_end=True` retained the best checkpoint. In hindsight ~6–8 epochs
would have sufficed; 20 was harmless given best-checkpoint selection.

---

## 8. AI usage

- **Pre-labeling (with full human review).** I used a Groq LLM (`llama-3.3-70b-versatile`,
  `scripts/prelabel.py`) to suggest an initial label for each collected comment, given my label
  definitions and edge-case rules. **I reviewed and set the final label on every row myself.** The
  model systematically over-predicted `evidence_based` (it tagged a video-game joke and plain
  appreciation comments as evidence_based) and struggled on the anecdote↔unsupported_claim boundary,
  so I overrode a large share of its suggestions and reclassified many comments as out-of-scope.
- **Candidate harvesting.** I used the same LLM (`scripts/collect_evidence_candidates.py`) to surface
  *likely* `evidence_based` comments from study/myth-busting videos so I didn't have to read every
  comment to find the rare class. I confirmed or rejected each candidate against the rubric before
  it entered the dataset.
- **Error-pattern analysis (this report).** I pasted my 6 misclassified test examples into an AI
  assistant and asked it to surface common themes. It proposed the over-prediction-of-unsupported
  and evidence↔unsupported patterns (which I verified and kept) and a "short post" theme (which I
  checked against the actual posts and **discarded** — see §3).
- **Tooling and drafting assistance.** I used an AI coding assistant to help write the collection
  scripts and draft this documentation. All numbers, labels, and the final analysis were verified
  by me against the notebook output and the actual data.

---

## 9. Repository contents

| file | what it is |
|---|---|
| `planning.md` | design notes: label definitions, edge-case rules, data plan, eval reasoning, 6 documented difficult cases |
| `V4_clean_for_notebook.csv` | final labeled dataset (207 rows, `text,label,notes`) |
| `baseline_results.md` | zero-shot baseline results + pre-registered hypothesis |
| `evaluation_results.json` | baseline vs fine-tuned metrics (from the notebook) |
| `confusion_matrix.png` | fine-tuned confusion matrix image |
| `scripts/` | collection + pre-labeling scripts |
