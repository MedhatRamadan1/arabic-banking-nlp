"""Separate classifier errors from extraction errors using reference intents."""
from collections import Counter

from sklearn.metrics import accuracy_score, confusion_matrix, f1_score

import baseline_entities
from entities import FIELDS, extract
from model import INTENTS, ROOT, STYLES, fit, load_data, save


def metrics(rows):
    gold = [r["intent"] for r in rows]
    guesses = [r["prediction"] for r in rows]
    accuracy = accuracy_score(gold, guesses)
    macro = f1_score(gold, guesses, labels=INTENTS, average="macro", zero_division=0)
    return dict(n=len(rows), accuracy=round(accuracy, 6), macro_f1=round(macro, 6))


def audit(rows, predictions, extractor):
    output = []
    for row, guess in zip(rows, predictions, strict=True):
        result = dict(row, prediction=guess)
        # Report both what the pipeline returned and what the rules alone did.
        slots = extractor(row["text"], row["intent"])
        actual = extractor(row["text"], guess)
        result.update({"out_" + key: value for key, value in actual.items()})
        if "amount" in row:
            result.update({"forced_" + key: value for key, value in slots.items()})
            wrong = [k for k in FIELDS if slots[k] != row[k]]
            result["slot_errors"] = "|".join(wrong)
            if guess != row["intent"]:
                result["error"] = "both" if wrong else "intent"
            else:
                result["error"] = "extraction" if wrong else "correct"
        output.append(result)
    return output


def field_scores(rows, split, stage):
    transfers = [r for r in rows if r["intent"] == "transfer"]
    scores = []
    for key in FIELDS:
        pairs = [(r[key], r["forced_" + key]) for r in transfers]
        correct = sum(bool(g) and g == p for g, p in pairs)
        predicted = sum(bool(p) for g, p in pairs)
        support = sum(bool(g) for g, p in pairs)
        total = predicted + support
        scores.append(dict(split=split, rules=stage, field=key, correct=correct, predicted=predicted,
                           gold=support, f1=round(2 * correct / total, 6) if total else ""))
    return scores


def language_experiment(train, validation):
    # Blocks of four IDs encode parallel versions of one scenario.
    matched = [r for r in train if r["style"] == STYLES[((int(r["id"][1:]) - 1) // 4) % 4]]
    groups = {"msa": [r for r in train if r["style"] == "MSA"],
              "arabic": [r for r in train if r["style"] in STYLES[:2]],
              "matched": matched, "full": train}
    scores = []
    for stage, subset in groups.items():
        guesses = fit(subset, "logistic").predict([r["text"] for r in validation])
        rows = [dict(r, prediction=p) for r, p in zip(validation, guesses, strict=True)]
        for style in ["All", *STYLES]:
            part = [r for r in rows if style == "All" or r["style"] == style]
            scores.append(dict(stage=stage, train_size=len(subset), style=style, **metrics(part)))
    return scores


def run(train, extra, sets, folder):
    folder.mkdir(exist_ok=True, parents=True)
    summary, matrices, fields, styles = [], [], [], []
    for stage, training, extractor in [("before", train, baseline_entities.extract),
                                       ("after", train + extra, extract)]:
        for name in ("svm", "logistic"):
            pipeline = fit(training, name)
            for split, rows in sets.items():
                predicted = pipeline.predict([r["text"] for r in rows])
                checked = audit(rows, predicted, extractor)
                save(folder / f"{split}_{stage}_{name}.csv", checked)
                info = dict(split=split, stage=stage, model=name, train_size=len(training))
                result = dict(**info, **metrics(checked))
                if "amount" in rows[0]:
                    counts = Counter(r["error"] for r in checked)
                    result.update(intent_only=counts["intent"], extraction_only=counts["extraction"],
                                  both=counts["both"], exact=counts["correct"])
                    if name == "svm":
                        fields.extend(field_scores(checked, split, stage))
                summary.append(result)
                print(result)
                for style in STYLES:
                    sample = [r for r in checked if r["style"] == style]
                    if sample:
                        styles.append(dict(**info, style=style, **metrics(sample)))
                matrix = confusion_matrix([r["intent"] for r in checked], predicted, labels=INTENTS)
                for label, values in zip(INTENTS, matrix):
                    matrices.append(dict(**info, actual=label, **dict(zip(INTENTS, values))))
            if stage == "after" and name == "logistic" and "validation" in sets:
                texts = (ROOT / "examples.txt").read_text(encoding="utf8").splitlines()
                examples = [dict(text=t, intent=g, **extract(t, g)) for t, g in zip(texts, pipeline.predict(texts))]
                save(folder / "examples.csv", examples)
    save(folder / "comparison.csv", summary)
    save(folder / "styles.csv", styles)
    save(folder / "confusion.csv", matrices)
    if fields:
        save(folder / "entities.csv", fields)
    if "validation" in sets:
        save(folder / "language.csv", language_experiment(train, sets["validation"]))


if __name__ == "__main__":
    run(*load_data(), ROOT / "results")
