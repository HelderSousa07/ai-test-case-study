# Evaluation report

5 stories. Duplicates: lower is better; everything else: higher is better. Invalid output scores 0 on every metric. API errors (outage, quota) are left out of the averages.

## Summary (average over stories)

| Prompt | Model | Valid format | Valid on 1st try | Criteria covered | Traceable sources | Expected sources | Expected facts | Duplicates | Cases | API errors |
|---|---|---|---|---|---|---|---|---|---|---|
| no-wiki | mock | 100% | 100% | 100% | 0% | 0% | 4% | 0% | 30 | 0 |
| no-wiki | gemini/gemini-3.5-flash | 100% | 100% | 100% | 0% | 0% | 37% | 0% | 47 | 0 |
| v1 | mock | 100% | 100% | 100% | 100% | 63% | 4% | 0% | 30 | 0 |
| v1 | gemini/gemini-3.5-flash | 100% | 100% | 100% | 100% | 100% | 96% | 0% | 37 | 0 |
| v2 | mock | 100% | 100% | 100% | 100% | 63% | 4% | 0% | 30 | 0 |
| v2 | gemini/gemini-3.5-flash | 100% | 100% | 100% | 100% | 95% | 96% | 2% | 52 | 0 |

## Per story

| Prompt | Model | Story | Valid format | Valid on 1st try | Criteria covered | Traceable sources | Expected sources | Expected facts | Duplicates | Cases |
|---|---|---|---|---|---|---|---|---|---|---|
| no-wiki | mock | SHOP-12 | 100% | 100% | 100% | 0% | 0% | 20% | 0% | 6 |
| no-wiki | mock | SHOP-20 | 100% | 100% | 100% | 0% | 0% | 0% | 0% | 6 |
| no-wiki | mock | SHOP-31 | 100% | 100% | 100% | 0% | 0% | 0% | 0% | 6 |
| no-wiki | mock | SHOP-45 | 100% | 100% | 100% | 0% | 0% | 0% | 0% | 6 |
| no-wiki | mock | SHOP-52 | 100% | 100% | 100% | 0% | 0% | 0% | 0% | 6 |
| no-wiki | gemini/gemini-3.5-flash | SHOP-12 | 100% | 100% | 100% | 0% | 0% | 40% | 0% | 9 |
| no-wiki | gemini/gemini-3.5-flash | SHOP-20 | 100% | 100% | 100% | 0% | 0% | 67% | 0% | 9 |
| no-wiki | gemini/gemini-3.5-flash | SHOP-31 | 100% | 100% | 100% | 0% | 0% | 40% | 0% | 10 |
| no-wiki | gemini/gemini-3.5-flash | SHOP-45 | 100% | 100% | 100% | 0% | 0% | 40% | 0% | 8 |
| no-wiki | gemini/gemini-3.5-flash | SHOP-52 | 100% | 100% | 100% | 0% | 0% | 0% | 0% | 11 |
| v1 | mock | SHOP-12 | 100% | 100% | 100% | 100% | 50% | 20% | 0% | 6 |
| v1 | mock | SHOP-20 | 100% | 100% | 100% | 100% | 100% | 0% | 0% | 6 |
| v1 | mock | SHOP-31 | 100% | 100% | 100% | 100% | 33% | 0% | 0% | 6 |
| v1 | mock | SHOP-45 | 100% | 100% | 100% | 100% | 67% | 0% | 0% | 6 |
| v1 | mock | SHOP-52 | 100% | 100% | 100% | 100% | 67% | 0% | 0% | 6 |
| v1 | gemini/gemini-3.5-flash | SHOP-12 | 100% | 100% | 100% | 100% | 100% | 80% | 0% | 11 |
| v1 | gemini/gemini-3.5-flash | SHOP-20 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 7 |
| v1 | gemini/gemini-3.5-flash | SHOP-31 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 4 |
| v1 | gemini/gemini-3.5-flash | SHOP-45 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 9 |
| v1 | gemini/gemini-3.5-flash | SHOP-52 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 6 |
| v2 | mock | SHOP-12 | 100% | 100% | 100% | 100% | 50% | 20% | 0% | 6 |
| v2 | mock | SHOP-20 | 100% | 100% | 100% | 100% | 100% | 0% | 0% | 6 |
| v2 | mock | SHOP-31 | 100% | 100% | 100% | 100% | 33% | 0% | 0% | 6 |
| v2 | mock | SHOP-45 | 100% | 100% | 100% | 100% | 67% | 0% | 0% | 6 |
| v2 | mock | SHOP-52 | 100% | 100% | 100% | 100% | 67% | 0% | 0% | 6 |
| v2 | gemini/gemini-3.5-flash | SHOP-12 | 100% | 100% | 100% | 100% | 75% | 80% | 9% | 11 |
| v2 | gemini/gemini-3.5-flash | SHOP-20 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 9 |
| v2 | gemini/gemini-3.5-flash | SHOP-31 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 9 |
| v2 | gemini/gemini-3.5-flash | SHOP-45 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 10 |
| v2 | gemini/gemini-3.5-flash | SHOP-52 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 13 |
