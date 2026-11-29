# Evaluation report

8 bug notes. Invented values (money, numbers, quoted text that appear in no input): lower is better; everything else: higher is better. Invalid output scores the worst on every metric. API errors (outage, quota) are left out of the averages.

## Summary (average per bug note)

| Prompt | Model | Valid format | Valid on 1st try | Right criterion | Expected result facts | Note facts kept | Environment right | Invented values | Bugs | API errors |
|---|---|---|---|---|---|---|---|---|---|---|
| bug-note-only | mock | 100% | 100% | 12% | 75% | 100% | 12% | 0% | 8 | 0 |
| bug-v1 | mock | 100% | 100% | 12% | 75% | 100% | 12% | 0% | 8 | 0 |

## Per bug note

| Prompt | Model | Bug note | Valid format | Valid on 1st try | Right criterion | Expected result facts | Note facts kept | Environment right | Invented values | Bugs |
|---|---|---|---|---|---|---|---|---|---|---|
| bug-note-only | mock | SHOP-12-B1 | 100% | 100% | 0% | 100% | 100% | 0% | 0% | 1 |
| bug-note-only | mock | SHOP-12-B2 | 100% | 100% | 0% | 0% | 100% | 0% | 0% | 1 |
| bug-note-only | mock | SHOP-20-B1 | 100% | 100% | 0% | 100% | 100% | 0% | 0% | 1 |
| bug-note-only | mock | SHOP-20-B2 | 100% | 100% | 0% | 100% | 100% | 100% | 0% | 1 |
| bug-note-only | mock | SHOP-31-B1 | 100% | 100% | 0% | 100% | 100% | 0% | 0% | 1 |
| bug-note-only | mock | SHOP-45-B1 | 100% | 100% | 0% | 100% | 100% | 0% | 0% | 1 |
| bug-note-only | mock | SHOP-52-B1 | 100% | 100% | 0% | 0% | 100% | 0% | 0% | 1 |
| bug-note-only | mock | SHOP-52-B2 | 100% | 100% | 100% | 100% | 100% | 0% | 0% | 1 |
| bug-v1 | mock | SHOP-12-B1 | 100% | 100% | 0% | 100% | 100% | 0% | 0% | 1 |
| bug-v1 | mock | SHOP-12-B2 | 100% | 100% | 0% | 0% | 100% | 0% | 0% | 1 |
| bug-v1 | mock | SHOP-20-B1 | 100% | 100% | 0% | 100% | 100% | 0% | 0% | 1 |
| bug-v1 | mock | SHOP-20-B2 | 100% | 100% | 0% | 100% | 100% | 100% | 0% | 1 |
| bug-v1 | mock | SHOP-31-B1 | 100% | 100% | 0% | 100% | 100% | 0% | 0% | 1 |
| bug-v1 | mock | SHOP-45-B1 | 100% | 100% | 0% | 100% | 100% | 0% | 0% | 1 |
| bug-v1 | mock | SHOP-52-B1 | 100% | 100% | 0% | 0% | 100% | 0% | 0% | 1 |
| bug-v1 | mock | SHOP-52-B2 | 100% | 100% | 100% | 100% | 100% | 0% | 0% | 1 |
