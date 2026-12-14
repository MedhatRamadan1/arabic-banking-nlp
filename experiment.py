"""Reproduce the data experiments or classify a single message."""
import argparse
import json
from pathlib import Path

from compare import run
from entities import extract
from model import ROOT, fit, human_test, load_data


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--test", type=Path, help="Additional messages in the test workbook")
    mode.add_argument("--text", help="Classify one message with the expanded training data")
    parser.add_argument("--model", choices=["svm", "logistic"], default="logistic", help="Classifier for --text")
    args = parser.parse_args()
    train, extra, sets = load_data()
    if args.text is not None:
        if not args.text.strip():
            parser.error("Enter a non-empty message")
        intent = fit(train + extra, args.model).predict([args.text])[0]
        print(json.dumps(dict(intent=intent, **extract(args.text, intent)), ensure_ascii=False))
        return
    if args.test:
        known = train + extra + [row for part in sets.values() for row in part]
        run(train, extra, {"additional": human_test(args.test, known)}, ROOT / "private-results")
    else:
        run(train, extra, sets, ROOT / "results")


if __name__ == "__main__":
    main()
