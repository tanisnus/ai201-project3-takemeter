# Baseline Results — Zero-Shot LLM (Milestone 4)

**Setup:** Zero-shot classification baseline run on the locked test set, before any
fine-tuning. The prompt used the three label definitions and decision rules from
`planning.md`, and instructed the model to output only the label name.

- **Model:** Groq `llama-3.3-70b-versatile`
- **Test set:** 32 examples (held-out 15% split; stratified)
- **Parseable responses:** 32 / 32 (0 unparseable, well under the 10% threshold)

## Overall

- **Accuracy: 0.938** (30 / 32 correct)
- **Macro-F1: 0.93**

## Per-class metrics

| label | precision | recall | f1 | support | notes |
|---|---:|---:|---:|---:|---|
| anecdote | 0.94 | 1.00 | 0.97 | 15 | caught all 15; 1 non-anecdote misclassified as anecdote |
| unsupported_claim | 0.90 | 0.90 | 0.90 | 10 | caught 9 of 10 |
| evidence_based | 1.00 | 0.86 | 0.92 | 7 | caught 6 of 7; never falsely predicted |
| **macro avg** | 0.95 | 0.92 | 0.93 | 32 | |
| **weighted avg** | 0.94 | 0.94 | 0.94 | 32 | |

## Reflection

**Where did the baseline struggle?**
Very little — only 2 of 32 test examples were misclassified. The single consistent soft spot
was **`evidence_based` recall (0.86)**: the model missed 1 of the 7 true evidence_based
comments. This matches expectation — evidence_based is the subtlest class (a real mechanism /
study / number vs. decorative-sounding claims), and it is the rarest in the data, so it is the
hardest to *catch* (recall) even though the model was never wrong when it *did* predict it
(precision 1.00). With only 7 evidence_based examples in the test set, that "miss" is a single
comment, so the metric is coarse.

**Specific label confusions:**
I had predicted heavy **anecdote ↔ unsupported_claim** confusion (the Edge Case A boundary:
personal result vs. generalized rule). That largely did **not** happen — anecdote recall was
perfect (1.00) and unsupported_claim only missed 1 of 10. The decision rules included in the
prompt appear to have handled that boundary well. The remaining errors were 1 missed
evidence_based and 1 missed unsupported_claim.

**Important context:** This zero-shot baseline already clears every "good enough" target from
`planning.md` §6 (macro-F1 >= 0.70, no class F1 < 0.60, evidence_based recall >= 0.65). The task
is therefore "easy" for a strong general LLM, which sets a **high bar** for the fine-tuned model.

## Hypothesis (to test after fine-tuning)

1. The fine-tuned DistilBERT model (trained on only 144 examples) may **struggle to match the
   0.93 macro-F1** of the zero-shot LLM, simply because it is a much smaller model with far less
   world knowledge and a tiny training set.
2. If the fine-tuned model has a weak class, it will most likely be **`evidence_based`**, since
   that class has the fewest training examples (32 in train) and requires the most nuanced
   reasoning. I expect its `evidence_based` recall to be the metric most at risk of falling below
   the baseline.
3. I expect the fine-tuned model to do comparatively well on **`anecdote`**, the majority class
   with the most training examples (67 in train).

*These predictions will be checked against the fine-tuned model's confusion matrix and per-class
report in the evaluation milestone.*
