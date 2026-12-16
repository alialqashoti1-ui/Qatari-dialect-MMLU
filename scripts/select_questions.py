"""
Pick 18 random questions from each of 7 subjects in DialectalArabicMMLU
and save them to two Excel files: English | Qatari (empty, for the translators),
and MSA | Saudi | Emirati (for reference).

Setup (once):   pip install datasets pandas openpyxl
Run:            python scripts/select_questions.py
Output:         questions_English_Qatari.xlsx and questions_MSA_Saudi_Emirati.xlsx
"""
import random

import pandas as pd
from datasets import load_dataset
from openpyxl.styles import Alignment, Font, PatternFill

SEED = 42            # fixed so anyone rerunning gets the same questions; report it in the paper
PER_SUBJECT = 18
# Elementary Mathematics plus six everyday-language subjects, where dialect shows more.
# To swap a subject, change its name here (spelling as on the dataset page).
STEM = [
    "elementary mathematics", "sociology", "marketing", "public relations",
    "high school psychology", "global facts", "nutrition",
]
# Version labels as used in the dataset -> column names in the Excel file.
# If the script stops and says a label wasn't found, fix the left-hand side here.
VERSIONS = {"ENG": "English", "MSA": "MSA", "KSA": "Saudi", "UAE": "Emirati"}


def norm(s):
    return str(s).lower().replace("_", " ").strip()


df = load_dataset("MBZUAI/Dialectal-Arabic-MMLU", split="test").to_pandas()
df["subject"] = df["domain"].map(norm)

labels = set(df["dialect"].unique())
missing = [v for v in VERSIONS if v not in labels]
if missing:
    raise SystemExit(f"Version labels not found: {missing}. Labels in the data: {sorted(labels)}")
missing_subj = [s for s in STEM if s not in set(df["subject"])]
if missing_subj:
    raise SystemExit(f"Subjects not found: {missing_subj}. "
                     f"Subjects in the data: {sorted(set(df['subject']))}")

df = df[df["subject"].isin(STEM) & df["dialect"].isin(VERSIONS)]
rng = random.Random(SEED)
rows, warnings = [], []

for subj in STEM:
    s = df[df["subject"] == subj]
    # keep only questions that exist in all four versions
    counts = s.groupby("qid")["dialect"].nunique()
    complete = sorted(counts[counts == len(VERSIONS)].index.tolist())
    if len(complete) < PER_SUBJECT:
        raise SystemExit(f"Only {len(complete)} complete questions in {subj}")
    for qid in sorted(rng.sample(complete, PER_SUBJECT)):
        row = {"No.": len(rows) + 1, "Subject": subj.title(), "qid": int(qid)}
        answers = set()
        for code, name in VERSIONS.items():
            r = s[(s["qid"] == qid) & (s["dialect"] == code)].iloc[0]
            answers.add(int(r["answer"]))
            row[f"{name} question"] = r["question"]
            for i, letter in enumerate("ABCD"):
                row[f"{name} {letter}"] = r["choices"][i]
            if code == "ENG":
                row["Answer"] = "ABCD"[int(r["answer"])]
        if len(answers) > 1:
            warnings.append(f"{subj} qid {qid}: answer key differs between versions")
        rows.append(row)

# Two files, matched by "No.":
#   1) English next to the empty Qatari columns, for the translators
#   2) MSA, Saudi and Emirati side by side, for reference
KEY = ["No.", "Subject", "qid", "Answer"]
PARTS = ["question", "A", "B", "C", "D"]
ARABIC = ("MSA", "Saudi", "Emirati", "Qatari")

out = pd.DataFrame(rows)
for part in PARTS:
    out[f"Qatari {part}"] = ""
for c in ["Translated by", "Checked by", "Notes"]:
    out[c] = ""

def cols_for(versions):
    cols = list(KEY)
    for part in PARTS:
        cols += [f"{v} {part}" for v in versions]
    return cols

def write_excel(cols, path, sheet, about_extra):
    data = out[cols]
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        data.to_excel(xw, sheet_name=sheet, index=False)
        ws = xw.sheets[sheet]
        ws.freeze_panes = "E2"  # keeps No., Subject, qid and Answer visible while scrolling
        head_fill = PatternFill("solid", fgColor="1F5F5B")
        qatari_fill = PatternFill("solid", fgColor="FFF4D6")
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = head_fill
            cell.alignment = Alignment(wrap_text=True, vertical="center")
        for col_idx, name in enumerate(cols, start=1):
            letter = ws.cell(row=1, column=col_idx).column_letter
            if name.endswith("question"):
                width = 50
            elif name in ("No.", "qid", "Answer"):
                width = 8
            elif name == "Subject":
                width = 22
            else:
                width = 24
            ws.column_dimensions[letter].width = width
            arabic = name.startswith(ARABIC)
            for cell in next(ws.iter_cols(min_col=col_idx, max_col=col_idx, min_row=2)):
                cell.alignment = Alignment(wrap_text=True, vertical="top",
                                           readingOrder=2 if arabic else 1)
                if name.startswith("Qatari"):
                    cell.fill = qatari_fill
        info = xw.book.create_sheet("About")
        info.append(["Source", "MBZUAI/Dialectal-Arabic-MMLU (Hugging Face, test split)"])
        info.append(["Subjects", ", ".join(s.title() for s in STEM)])
        info.append(["Per subject", PER_SUBJECT])
        info.append(["Total", len(data)])
        info.append(["Random seed", SEED])
        info.append(["Matching", "Rows match the other file by the No. column"])
        for row in about_extra:
            info.append(row)
        info.column_dimensions["A"].width = 18
        info.column_dimensions["B"].width = 100

OUT_TRANSLATE = "questions_English_Qatari.xlsx"
OUT_REFERENCE = "questions_MSA_Saudi_Emirati.xlsx"
write_excel(cols_for(["English", "Qatari"]) + ["Translated by", "Checked by", "Notes"],
            OUT_TRANSLATE, "English-Qatari",
            [["Translation rules",
              "Translate from the English; check the MSA file for scientific terms. Keep the option "
              "order. Leave numbers, formulas, symbols and code as they are. Write it the way a "
              "Qatari would say it."]])
write_excel(cols_for(["MSA", "Saudi", "Emirati"]), OUT_REFERENCE, "MSA-Saudi-Emirati", [])

print(f"Saved {len(out)} questions to {OUT_TRANSLATE} and {OUT_REFERENCE}")
for w in warnings:
    print("Warning:", w)
