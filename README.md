# Arabic banking NLP

How would a banking chatbot understand messages like "حول 500 جنيه لأحمد" or "7awel 250 egp le Omar"? What if the customer is simply asking about transfer fees?

I built this project to explore how traditional machine learning and rule-based techniques can work together to understand banking requests written in Egyptian Arabic, Modern Standard Arabic, Franco-Arabic, and a mix of Arabic and English.

The system classifies messages into seven banking intents and extracts relevant information such as amounts, currencies, recipient names, phone numbers, and dates.

I compared Logistic Regression and Linear SVM using TF-IDF features, analyzed their mistakes, and improved the training data based on the errors I found.

The final model achieved 90.5% intent classification accuracy on 84 held-out synthetic messages, compared to 76.2% before the improvements.

[Annotation guide](ANNOTATION.md) · [Error analysis](ERROR_ANALYSIS.md) · [Notebook](walkthrough.ipynb) · [Excel review](Review.xlsx) · [Results](results/comparison.csv)

## Run locally

Use Python 3.12 in a fresh virtual environment. From the repository root:

~~~bash
python -m pip install -r requirements.txt
python experiment.py --text "عايزك تبعت حوالي الفين ونص لصاحبي موحا"
python experiment.py --model svm --text "7awel 250 egp le ahmed"
python experiment.py
~~~

The first example returns the following fields. The schema records a nominal amount for approximate phrases.

~~~json
{"intent":"transfer","amount":"2500","currency":"","beneficiary":"موحا","phone":"","date":""}
~~~

The CLI fits a fresh classifier on local data each time. It analyzes text offline and has no bank connection. Both **python experiment.py** and **python compare.py** regenerate all CSV reports. The notebook uses the same dependencies inside a Jupyter kernel. Review.xlsx is a snapshot of this run.

## Experiment

Both classifiers use character TF-IDF with 2–5 character sequences, sublinear term frequency and balanced class weights. Each pipeline fits its vocabulary on training messages only. Logistic regression uses alpha 0.25. Linear SVM uses C 1. Only message text enters the classifier. The hyperparameters stay fixed across the two training sizes.

| Evaluation set | Model | Accuracy before → after | Macro F1 before → after | Full matches before → after |
|---|---|---:|---:|---:|
| Validation, 180 | Logistic | 76.7% → 85.6% | .709 → .812 | 125 → 154 |
| Validation, 180 | SVM | 76.7% → 84.4% | .708 → .789 | 125 → 152 |
| Author review, 38 | Logistic | 73.7% → 97.4% | .712 → .962 | 26 → 37 |
| Author review, 38 | SVM | 78.9% → 97.4% | .761 → .962 | 28 → 37 |
| Synthetic holdout, 84 | **Logistic** | **76.2% → 90.5%** | **.758 → .904** | **58 → 75** |
| Synthetic holdout, 84 | SVM | 73.8% → 89.3% | .733 → .893 | 55 → 74 |

**Model selection.** Logistic regression has the higher post-augmentation validation macro F1 and is the default. Its holdout advantage over SVM amounts to one message. Both models saw 720 examples initially and 860 after expansion. Intent scores isolate the training-data change. Full matches include the separate changes to extraction rules.

### Where did the gains come from?

| Writing style | Correct intents before | Correct intents after |
|---|---:|---:|
| MSA | 15/21 | 19/21 |
| Egyptian | 15/21 | 18/21 |
| Franco | 18/21 | 21/21 |
| Mixed | 16/21 | 18/21 |

Each slice has three examples per class. These small counts limit precision. [Per-style metrics](results/styles.csv) and [confusion matrices](results/confusion.csv) include both models.

In a separate [fixed-size experiment](results/language.csv), 180 MSA training messages gave 55.6% accuracy on the original validation set. Rotating one writing style per scenario at the same size gave 73.9%. This comparison holds scenario count fixed. The main augmentation experiment changes both the sample size and the mix of examples.

## Data and evaluation protocol

| Source | Rows | Role |
|---|---:|---|
| [Original corpus](data/messages.csv) | 900 | 720 training, 180 validation. All versions of each phrase family stay together. |
| [Targeted additions](data/augment.csv) | 140 | Training only. Four styles, 35 rows each. |
| [Author messages](data/human.csv) | 38 | One writer. These prompted messages informed model development and rule changes. |
| [New evaluation](data/holdout.csv) | 84 | Synthetic cases fixed before adding training examples and revising the extractor. |

The 1,162 unique messages include 1,124 AI-generated examples and 38 author-provided messages. The original synthetic corpus has 225 scenarios in 117 phrase families. New examples and the holdout share an authoring process and some vocabulary. Code checks normalized exact duplicates and original group overlap. Similar meanings and correlated phrasings can remain. The 38-message score measures a revisit to known problems. A separate collection from new writers would be needed to estimate real-world performance.

The 14 [demo inputs](examples.txt) are outside the scored sets. The project uses fictional data and masked numbers. Public topics from [InstaPay Egypt](https://www.instapay.eg/?lang=ar) and the [ArBanking77 paper](https://aclanthology.org/2023.arabicnlp-1.22/) informed the scope. All training utterances were generated for this project. AI assistance was used for data generation, implementation, annotation review and documentation.

## How to read the reports

- **Accuracy** measures correct intents. **Macro F1** averages the seven per-class F1 scores with equal weight. A class with no support or predictions receives zero.
- **Full match** requires the intent and all five fields to match. Each [prediction row](results/holdout_after_logistic.csv) includes the actual pipeline output in out_ columns. The forced_ columns supply the reference intent to isolate rule errors. The error column distinguishes intent, extraction, both or correct.
- [Field F1](results/entities.csv) counts correct nonempty values on reference transfers. Empty matches earn no credit. Blank F1 denotes no reference or predicted values. Results are shared by both classifiers.
- For a new intent-only test, fill column C of the [template](template/Human-Test.xlsx), check the target labels and save a copy as Human-Test-new.xlsx. Run **python experiment.py --test Human-Test-new.xlsx**. This excludes empty rows and rejects repeated messages. Reports go to private-results. The workbook has no reference slots, so this mode scores intents only.
