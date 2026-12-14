"""Shared, leakage-checked data loading and model fitting."""
import csv
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.svm import LinearSVC
from threadpoolctl import threadpool_limits

from entities import extract

ROOT = Path(__file__).resolve().parent
STYLES = ["MSA", "Egyptian", "Franco", "Mixed"]
INTENTS = ["balance", "cancel", "fees", "history", "other", "status", "transfer"]


def read_rows(name):
    with (ROOT / "data" / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def save(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def canonical(text):
    return " ".join(text.casefold().split())


def load_data():
    original = read_rows("messages.csv")
    train = [r for r in original if r["split"] == "train"]
    validation = [r for r in original if r["split"] == "validation"]
    extra = read_rows("augment.csv")
    human = read_rows("human.csv")
    holdout = read_rows("holdout.csv")
    if {r["group_id"] for r in train} & {r["group_id"] for r in validation}:
        raise ValueError("Phrase family crossed the original split")
    sizes = [len(part) for part in (train, validation, extra, human, holdout)]
    if sizes != [720, 180, 140, 38, 84] or len(original) != 900:
        raise ValueError(f"Unexpected release sizes {sizes}")
    all_rows = original + extra + human + holdout
    for key in ("id", "text"):
        if len({canonical(r[key]) for r in all_rows}) != len(all_rows):
            raise ValueError(f"Duplicate {key}")
    for row in all_rows:
        if not row["text"].strip() or row["intent"] not in INTENTS or row["style"] not in STYLES:
            raise ValueError(row["id"])
    return train, extra, {"validation": validation, "human": human, "holdout": holdout}


def human_test(path, known):
    """Read additional filled prompts. The workbook provides intent labels only."""
    import openpyxl
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    seen = {canonical(r["text"]) for r in known}
    rows = []
    try:
        for uid, message, style, label in workbook["Test"].iter_rows(
            min_row=6, max_row=105, min_col=2, max_col=5, values_only=True
        ):
            text = str(message or "").strip()
            if not text:
                continue
            if canonical(text) in seen or label not in INTENTS or style not in STYLES:
                raise ValueError(f"Repeated message or invalid label in {uid}")
            seen.add(canonical(text))
            rows.append(dict(id=uid, text=text, style=style, intent=label))
    finally:
        workbook.close()
    if not rows or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Expected at least one message and unique IDs")
    return rows


def fit(rows, model="logistic"):
    """Fit IDF on training text only. No metadata or slot annotations enter X."""
    if model == "svm":
        classifier = LinearSVC(C=1, class_weight="balanced", random_state=17)
    elif model == "logistic":
        classifier = LogisticRegression(alpha=0.25, class_weight="balanced", max_iter=600, random_state=17)
    else:
        raise ValueError(model)
    pipeline = make_pipeline(
        TfidfVectorizer(analyzer="char", ngram_range=(2, 5), sublinear_tf=True),
        classifier,
    )
    with threadpool_limits(limits=1):
        return pipeline.fit([r["text"] for r in rows], [r["intent"] for r in rows])
