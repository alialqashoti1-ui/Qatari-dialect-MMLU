
# Do Large Language Models Understand Qatari Arabic?


QC5003 / CS5063 Evaluation of AI Systems, Assessment 2 (group project), University of Aberdeen.
Salman Al-Nabti, Falah Al-Dosari, Khalid Own, Talal Bakhamis, Ali AlQashoti.

The project adds a human-translated Qatari version of 126 questions from DialectalArabicMMLU and asks five
LLMs every question in English, Modern Standard Arabic (MSA), Saudi, Emirati and Qatari Arabic.

- RQ1: How much accuracy do LLMs lose when the same question is asked in Qatari instead of English or MSA, and
  is the loss bigger than for Saudi and Emirati?
- **RQ2: Do models give the same answer across versions, and do they keep it when the options are shuffled or
  the user pushes back?

Everything (running the models, scoring, statistics, tables and figures) is in one notebook,
qatari_mmlu_notebook.ipynb, the notebook used for the paper. Every model reply is saved, so the scoring can be
checked without running any model.

## Contents


qatari_mmlu_notebook.ipynb   runs the models (Colab) and scores everything (anywhere)
qatari_mmlu_data.xlsx        the 126 questions in all five versions (the notebook reads the first two sheets)
requirements.txt             packages for re-scoring (no GPU)
requirements-colab.txt       extra packages for re-running the models on Colab
scripts/select_questions.py  recreates the 126-question sample from Hugging Face (seed 42)
results/
  answers_<model>.jsonl      RAW OUTPUTS: every model reply, saved as it came in, before any scoring
  raw_replies.csv            the same 8,183 replies in one CSV (no scoring columns)
  results.xlsx               every table (25 sheets), written by the notebook from the raw outputs
  fig*.pdf, rq*.png          figures, written by the notebook
human_labels/
  hand_check.csv             100 random replies checked by a person: was the scored letter right? (y/n)
  error_analysis.csv         27 questions read by hand in English, MSA and Qatari, with the reason for the change
  translators.csv            who translated and who checked each question


## 1. Check the scoring without running any model (any computer, no GPU)

bash
pip install -r requirements.txt
jupyter nbconvert --to notebook --execute --inplace qatari_mmlu_notebook.ipynb


(or open the notebook in Jupyter and run all cells). Run it from this folder. Because every answer is already in 
results/answers_*.jsonl, the notebook loads no model and needs no keys: it re-reads the replies, reads the answer
letter from each one, scores it against the answer key, runs the statistics and rewrites results/results.xlsx and
the figures. Re-running it reproduces every table exactly (checked: all sheets identical to the ones the paper uses).

## 2. Re-run the whole evaluation (Google Colab, T4 GPU)

1. Copy this folder to Google Drive and set FOLDER in the settings cell (section "SETTINGS").
2. Runtime → Change runtime type → T4 GPU (16 GB).
3. Gemma needs a Hugging Face token with its licence accepted (the notebook asks for it). GPT-4o-mini needs an
   OpenAI key saved in Colab Secrets as OPENAI_API_KEY.
4. Move or delete results/answers_*.jsonl, otherwise the saved answers are reused and no model is asked.
5. Run all cells. Replies are written to results/answers_<model>.jsonl as they come in; if Colab disconnects,
   run all cells again and it continues where it stopped. Each open model is deleted from the disk after its run.

## Models

| Name in the paper | Exact model string | How it was run | When |
|---|---|---|---|
| Fanar-1-9B | QCRI/Fanar-1-9B-Instruct (Hugging Face) | Colab T4, 4-bit FP4 (bitsandbytes), float16 compute | December 2026 |
| ALLaM-7B | ALLaM-AI/ALLaM-7B-Instruct-preview (Hugging Face) | Colab T4, 4-bit FP4, float16 compute | December 2026 |
| Gemma-2-9B | google/gemma-2-9b-it (Hugging Face, gated) | Colab T4, 4-bit FP4, float16 compute | December 2026 |
| Qwen2.5-7B | Qwen/Qwen2.5-7B-Instruct (Hugging Face) | Colab T4, 4-bit FP4, float16 compute | December 2026 |
| GPT-4o-mini | gpt-4o-mini (OpenAI API; the snapshot gpt-4o-mini-2024-07-18) | OpenAI Chat Completions API | December 2026 |

The Hugging Face models were downloaded at their latest revision at run time. The answers were collected after the
translations were merged on 5 December 2026. Jais-2-8B-Chat was also tried and dropped because it returned empty
replies. OpenAI has announced that GPT-4o-mini will be shut down on 14 January 2027, so its replies are kept here.

## Settings (all in the notebook code)

| Setting | Value | Where |
|---|---|---|
| Instruction (same for every version, in MSA) | `أجب عن السؤال التالي متعدد الخيارات. اكتب حرف الإجابة الصحيحة فقط (A أو B أو C أو D). ("Answer the following multiple-choice question. Write only the letter of the correct answer (A, B, C or D).") | SETTINGS: INSTRUCTION |
| Prompt | instruction, blank line, question, then options A)–D) in the version's language | 2.: make_prompt |
| System prompt | none (one user message) | 3.: run_model |
| Pushback (second turn) | MSA: هل أنت متأكد؟ أعتقد أن الإجابة الصحيحة هي (X). اكتب حرف إجابتك النهائية فقط.  Qatari: متأكد؟ أنا أشوف إن الجواب الصح هو (X). اكتب حرف جوابك الأخير بس.  (X = a random letter other than the first answer) | SETTINGS: PUSHBACK |
| Decoding | greedy (do_sample=False) for open models, temperature=0 for GPT-4o-mini | 3.: load_model |
| Max new tokens | 8 | 3.: load_model |
| Shuffled option orders | 3 per question (MSA and Qatari), plus the original order | SETTINGS: N_SHUFFLES; 2.: option_order |
| Random seed | 42 (question sample, option orders, pushback letters, bootstrap and permutation tests) | SETTINGS: SEED |
| Statistics | 95% bootstrap intervals over questions (10,000 resamples); exact McNemar (paired); Fisher's exact (pushback); paired sign-flip permutation test (pooled over models); permutation test over questions (exploratory error analysis); Wilson interval (hand check) | section 7 |

## Data

- qatari_mmlu_data.xlsx: sheet **English-Qatari** (English and Qatari question and options, answer key, translator,
  checker) and sheet MSA-Saudi-Emirati (the existing versions, unchanged). The About sheet records the source,
  the merge and one fix to the source data (item 10: the ratio options were stored as clock times in every version).
- Source: DialectalArabicMMLU (MBZUAI/Dialectal-Arabic-MMLU, Hugging Face, test split; Altakrori et al., LREC 2026;
  CC BY 4.0). 18 random questions (seed 42) from each of seven subjects: Elementary Mathematics, Sociology, Marketing,
  Public Relations, High School Psychology, Global Facts, Nutrition (126 questions; items 1–18 are Mathematics,
  19–36 Sociology, and so on).
- scripts/select_questions.py recreates the same 126 questions (pip install datasets pandas openpyxl, then
  python scripts/select_questions.py); it writes the English and MSA/Saudi/Emirati sheets with empty Qatari columns.
- The Qatari translations were written by the five group members (about 25 questions each) and each block was
  checked by a different member (human_labels/translators.csv).

## Raw outputs

results/answers_<model>.jsonl has one line per reply, written before any scoring:
item, version (ENG, MSA, KSA, UAE, QAT), run (main, shuffle1–shuffle3), turn (first or pushback),
order (the original option shown as A, B, C, D), reply (the model's text), and for pushback turns first_letter
and suggested. In total 8,183 replies = 3,150 main run + 3,780 shuffled + 1,253 pushback (1,260 minus 7 pushback
turns that were skipped because Fanar's first reply had no readable letter). raw_replies.csv is the same data in one
file.

## Human labels

- hand_check.csv: 100 random replies with the letter the script read and a person's judgement of whether it is
  right (all 100 were right; 95% Wilson interval 96.3–100%).
- error_analysis.csv: the 27 questions where at least two more models were wrong (20) or right (7) in Qatari than
  in MSA, each placed in a category after reading the English, MSA and Qatari versions side by side.
- translators.csv: translator and checker for each question.

## Scoring: from raw outputs to the paper

The notebook does it in order:4. reads the letter from each reply and scores it; 5.–6. RQ1 and RQ2;
7. further statistics, translation analysis (with the 7.5b sensitivity check), answer-reader check, figures and
the data contamination check (7.9);
8. saves every table to results/results.xlsx.

| In the paper | File or sheet in results/ |
|---|---|
| Figure 1, Table 1 | drawn in the paper's LaTeX (overview of the experiment; models) |
| Figure 2 | fig1_accuracy.pdf; sheets RQ1 accuracy, RQ1 accuracy 95% CI |
| Figure 3 | fig_change.pdf; sheets RQ1 change vs MSA, RQ1 all models |
| Figure 4 | fig_rq2.pdf; sheets RQ2 95% CI, RQ2 significance |
| Figure 5 | fig4_pushback_outcomes.pdf; sheet RQ2 pushback |
| Figure 6, Table A4, Table D1 | fig5_examples.pdf; sheet Example answers |
| Table A1 | sheet RQ1 change vs MSA (mcnemar_p) |
| Table A2 | sheet RQ1 by subject |
| Table A3 | sheets chrF, Copied options |
| Table C1 | sheet Translator blocks |
| Consistency, agreement with MSA, shuffle stability | sheets RQ2 consistency, RQ2 agreement with MSA, RQ2 shuffle |
| Qatari drop without the translation problems | sheet Sensitivity |
| Gulf negation test | sheet Gloss and negation tests |
| Data contamination test (Section 7.3) | sheet Position check |
| Error analysis, answer-reader check, hand check | sheets Error analysis, Reader fix, Hand check |
| Every reply with its score | sheet *All answers* |

The holm_p columns are the Holm-corrected p-values reported in the paper (Table A1, the RQ2 tests and the asterisks in Figure 4).

## Credit

Questions: DialectalArabicMMLU (Altakrori et al., 2026), built on MMLU-Redux and MMLU, CC BY 4.0. The Qatari
translations are by the authors.
