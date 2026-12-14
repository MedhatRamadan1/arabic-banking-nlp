# Banking messages • Annotation guide

Read the entire message before assigning one intent. Preserve the exact message in **text**, including spelling, spacing and punctuation. Use only the current turn. When two independent requests compete, flag the message for adjudication before scoring.

## Decide what the customer wants now

| Label | Decision rule | Example |
|---|---|---|
| transfer | Initiate a payment, even with missing details | ابعت الفين لهنا |
| balance | Ask how much remains or is available | شوفلي حسابي في كم |
| history | Request previous entries, a statement or list of purchases | وريني آخر عمليتين |
| status | Ask about the outcome of an existing transfer | اتخصمت بس وصلت له؟ |
| fees | Ask what sending money costs, including indirect questions | لو حولت هيتاخد مني حاجة؟ |
| cancel | Stop, retract or prevent a transfer | ماتحولش الفلوس |
| other | Greeting or request outside the six supported intents | عايز ألغي الكارت |

### Close calls

- “أقدر أحول كام في اليوم؟” asks about a product limit. Assign **other**. “فاضل كام من فلوسي؟” asks for the customer's available funds. Assign **balance**.
- “التحويل اتلغى؟” asks what happened. Assign **status**. “الغي التحويل” requests action. Assign **cancel**.
- “ممكن تحول ٣٠٠؟” uses a question as a polite command. Assign **transfer**. “هتخصموا كام لو حولت ٣٠٠؟” asks about cost. Assign **fees**.
- For “حول ٥٠٠ قصدي ٦٠٠ لسارة”, use the final unambiguous correction. For “حول ٥٠٠ أو ٦٠٠ لسارة”, leave the amount empty. For “ابعت ٢٠٠ لمي أو ندى”, leave the beneficiary empty.
- For an isolated “كام؟”, record **other** and flag insufficient context. Review any disagreement over whether an out-of-scope message should be excluded.

## Extract five fields only for transfer

A blank cell means missing, ambiguous or out of scope. Preserve an explicit zero. The annotations describe the instruction as written.

| Field | Normalization |
|---|---|
| amount | Decimal numeric value in the stated unit. Convert ألفين to 2000, 1.5k to 1500 and ٢٬٥٠٠ to 2500. Exclude phone and calendar digits. |
| currency | Use EGP for Egyptian ج، جنيه، جني، egp and bare pound in this local sample. Use USD or EUR when explicit. Leave an omitted currency blank. |
| beneficiary | Copy the full name in its original script and case. Remove prepositions and time phrases. In لهنا, the name is هنا. A kinship term or number alone supplies no name. |
| phone | Store local mobile text including its leading zero. Use masked examples such as 010XXXX1234. Convert Arabic-Indic digits to ASCII. |
| date | Copy the time expression as stated, preserving relative words. Normalize Arabic-Indic digits and leave relative days unresolved. |

For “7awel 250 egp li Omar”, record transfer, 250, EGP and Omar. Leave phone and date empty. For “حوّل 300 ل010XXXX1234 بكرة”, record transfer, 300, 010XXXX1234 and بكرة. Leave currency and beneficiary empty.

## Decisions from review

| ID | Review decision | Rule for similar messages |
|---|---|---|
| H054 | Revise fees to status. The writer asks whether the transfer arrived. | Preserve the original prompt separately. The utterance determines the reference. |
| H037 | Use balance. A planned transfer explains why the customer asks about available funds. | Classify the current request even if a second action is mentioned. |
| H008 | Record الان as the time. Leave the name empty. | A relationship alone, including ابني and أبويا, gives no personal name. Preserve explicit timing words. |
| H050 | Record 2500 and موحا. | In this money context الفين ونص means two and a half thousand. Strip the role صاحبي before a name. Record the nominal value for حوالي. The schema cannot encode uncertainty and the value remains approximate. |
| H062 | Use cancel. | In El3'y, the apostrophe changes the Franco sound represented by 3. Preserve the original spelling. |

## Writing styles and metadata

- **MSA** uses formal Arabic grammar. **Egyptian** uses local vocabulary or syntax in Arabic script. A short phrase can fit both. Use the dominant reading and record uncertain cases for review.
- **Franco** renders spoken Arabic in Latin script, including numerals like 3 and 7. Embedded English prepositions or currency codes can appear. **Mixed** combines Arabic script with English lexical content, including English unit codes in this corpus.
- **id** is the stable row key. In messages.csv each consecutive block of four numeric IDs shares one scenario. **group_id** combines similar scenarios into a phrase family. All its variants belong to one **split**.
- In messages.csv, **features** stores selected generation tags separated by a vertical bar. Tags cover register, prefaces, negation and amount formatting. They provide partial descriptions and can omit co-occurring phenomena. **source** identifies synthetic authorship. Only **text** enters the classifier.
- For human.csv the style is the requested prompt style, which can differ from what the writer entered. The prompt column stores the initial intent. The intent column holds the reviewed label. The two other files use the same five slots, with provenance and split defined by filename in the README.

## Adjudicate before scoring

Have a second reader label the messages without seeing predictions or prompts. Compare intent and each slot. For a discrepancy, log the ID, competing labels, decisive words, rule and final choice. Clarify the rule, then review comparable rows. For the independent workbook, confirm each message expresses its assigned intent and style before running the test. Rewrite ambiguous prompts before the first run or preserve a documented correction. Record agreement before resolving conflicts. No second-reader agreement has been measured yet.
