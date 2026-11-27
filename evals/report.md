# Evaluation report

> **Warning:** gold not reviewed yet for SHOP-12, SHOP-20, SHOP-31, SHOP-45, SHOP-52; expected sources/facts are drafts.

5 stories. Duplicates: lower is better; everything else: higher is better. Invalid output scores 0 on every metric. API errors (outage, quota) are left out of the averages.

## Summary (average over stories)

| Prompt | Model | Valid format | Valid on 1st try | Criteria covered | Traceable sources | Expected sources | Expected facts | Duplicates | Cases | API errors |
|---|---|---|---|---|---|---|---|---|---|---|
| v1 | mock | 100% | 100% | 100% | 100% | 67% | 15% | 0% | 30 | 0 |
| v1 | gemini/gemini-3.5-flash | 100% | 100% | 100% | 100% | 100% | 95% | 0% | 35 | 0 |
| v2 | mock | 100% | 100% | 100% | 100% | 67% | 15% | 0% | 30 | 0 |
| v2 | gemini/gemini-3.5-flash | 100% | 100% | 100% | 100% | 100% | 100% | 4% | 51 | 0 |

## Per story

| Prompt | Model | Story | Valid format | Valid on 1st try | Criteria covered | Traceable sources | Expected sources | Expected facts | Duplicates | Cases |
|---|---|---|---|---|---|---|---|---|---|---|
| v1 | mock | SHOP-12 | 100% | 100% | 100% | 100% | 67% | 25% | 0% | 6 |
| v1 | mock | SHOP-20 | 100% | 100% | 100% | 100% | 100% | 0% | 0% | 6 |
| v1 | mock | SHOP-31 | 100% | 100% | 100% | 100% | 33% | 0% | 0% | 6 |
| v1 | mock | SHOP-45 | 100% | 100% | 100% | 100% | 67% | 0% | 0% | 6 |
| v1 | mock | SHOP-52 | 100% | 100% | 100% | 100% | 67% | 50% | 0% | 6 |
| v1 | gemini/gemini-3.5-flash | SHOP-12 | 100% | 100% | 100% | 100% | 100% | 75% | 0% | 10 |
| v1 | gemini/gemini-3.5-flash | SHOP-20 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 6 |
| v1 | gemini/gemini-3.5-flash | SHOP-31 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 6 |
| v1 | gemini/gemini-3.5-flash | SHOP-45 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 7 |
| v1 | gemini/gemini-3.5-flash | SHOP-52 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 6 |
| v2 | mock | SHOP-12 | 100% | 100% | 100% | 100% | 67% | 25% | 0% | 6 |
| v2 | mock | SHOP-20 | 100% | 100% | 100% | 100% | 100% | 0% | 0% | 6 |
| v2 | mock | SHOP-31 | 100% | 100% | 100% | 100% | 33% | 0% | 0% | 6 |
| v2 | mock | SHOP-45 | 100% | 100% | 100% | 100% | 67% | 0% | 0% | 6 |
| v2 | mock | SHOP-52 | 100% | 100% | 100% | 100% | 67% | 50% | 0% | 6 |
| v2 | gemini/gemini-3.5-flash | SHOP-12 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 12 |
| v2 | gemini/gemini-3.5-flash | SHOP-20 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 8 |
| v2 | gemini/gemini-3.5-flash | SHOP-31 | 100% | 100% | 100% | 100% | 100% | 100% | 22% | 9 |
| v2 | gemini/gemini-3.5-flash | SHOP-45 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 11 |
| v2 | gemini/gemini-3.5-flash | SHOP-52 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 11 |
