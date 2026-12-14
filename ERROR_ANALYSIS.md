# Error analysis

## What changed after the first review

A writer supplied 38 prompted messages. The initial SVM missed eight intents, including three greetings and three fee inquiries. We retained the original wording, corrected H054 from fees to status and kept the prompt in the data. The review informed 140 additional synthetic training messages. All seven classes are represented in each writing style.

| Intent | Added | Reason |
|---|---:|---|
| fees | 32 | Distinguish the cost of a hypothetical payment from an instruction to send money. |
| cancel | 32 | Cover negation, retraction, scheduled payments and alternate Franco spellings. |
| other | 32 | Include greetings on their own as well as help requests and thanks. |
| history | 12 | Separate past purchases from status checks on a single payment. |
| status | 12 | Cover reversals, failed payments and missing confirmations. |
| transfer | 12 | Include relationships, receiving subjects and indirect requests. |
| balance | 8 | Include remaining funds and cards in colloquial questions. |

The revised extractor matches compound amounts before shorter expressions, captures immediate time words, strips relationship descriptions and handles common clauses in which the recipient precedes the receiving verb. It removes phone and date spans before interpreting numbers.

| Review case | Observed failure | Revised behavior |
|---|---|---|
| H008 | The baseline read ابني الان as a name. | Record الان as time and leave the name blank. |
| H043 | The baseline treated ابويا as a personal name. | Return 1000 EGP and leave the unnamed beneficiary blank. |
| H050 | The rules read 2000 and included صاحبي in the name. Both classifiers initially predicted status. | Predict transfer, keep the nominal value 2500 and extract موحا. |
| H062 | Both models still predict history for El3'y el 3amaleya bta3et bokra. | The reference remains cancel. A spelling variant is a likely contributor. |

## What happened on the frozen sample?

Logistic regression corrected 13 intent predictions and introduced one new error, T064. The resulting net gain was 12 messages. For the 12 reference transfers, the original rules matched every field in five cases. The revised rules matched eleven. T077 was originally wrong in both stages. Its intent is now correct but the beneficiary is still missing.

| ID | Reference → prediction | Interpretation and next test |
|---|---|---|
| T009 | balance → transfer | An amount appears in a question about sufficient funds. Compare sufficiency questions with transfer commands using the same amount. |
| T014 | cancel → fees | فكك من is a colloquial request to abandon a plan. Collect more indirect cancellation commands. |
| T024 | cancel → status | pending introduces a condition. The action is رجّع. Contrast an instruction and a status question about the same pending transfer. |
| T046 | history → other | The writer asks about an earlier purchase using كنت دافع. Add past-tense purchase questions. |
| T060 | other → fees | The mixed expression of thanks contains help. Check more short closings from other writers. |
| T061 | status → cancel | The question asks whether a previous request was completed. Pair completed and cancelled forms. |
| T064 | status → fees | The expanded classifier lost a correct prediction for an update request. Test English status vocabulary across different subjects. |
| T066 | status → history | The message combines a double debit with failure to arrive. Review the decision when two symptoms occur together. |
| T077 | transfer → transfer | The extractor missed هشام after أريد أن يتلقى. The receiver pattern covers a limited set of verb frames. |

These are linguistic hypotheses from manual inspection of the outputs. The evaluation rows remain excluded from training. The holdout has no genuine bank logs or independently recruited speakers. Future revisions need another evaluation set.

[Before](results/holdout_before_logistic.csv) · [After](results/holdout_after_logistic.csv) · [Review messages](results/human_after_logistic.csv)
