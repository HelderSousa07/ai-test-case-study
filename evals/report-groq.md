# Evaluation report

> **Warning:** gold not reviewed yet for SHOP-12, SHOP-20, SHOP-31, SHOP-45, SHOP-52; expected sources/facts are drafts.

5 stories. Duplicates: lower is better; everything else: higher is better. Invalid output scores 0 on every metric. API errors (outage, quota) are left out of the averages.

## Summary (average over stories)

| Prompt | Model | Valid format | Valid on 1st try | Criteria covered | Traceable sources | Expected sources | Expected facts | Duplicates | Cases | API errors |
|---|---|---|---|---|---|---|---|---|---|---|
| no-wiki | groq/openai/gpt-oss-120b | 100% | 100% | 100% | 0% | 0% | 49% | 0% | 44 | 0 |
| v1 | groq/openai/gpt-oss-120b | 100% | 100% | 100% | 100% | 100% | 91% | 0% | 40 | 0 |
| v2 | groq/openai/gpt-oss-120b | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 56 | 0 |

## Per story

| Prompt | Model | Story | Valid format | Valid on 1st try | Criteria covered | Traceable sources | Expected sources | Expected facts | Duplicates | Cases |
|---|---|---|---|---|---|---|---|---|---|---|
| no-wiki | groq/openai/gpt-oss-120b | SHOP-12 | 100% | 100% | 100% | 0% | 0% | 50% | 0% | 7 |
| no-wiki | groq/openai/gpt-oss-120b | SHOP-20 | 100% | 100% | 100% | 0% | 0% | 67% | 0% | 10 |
| no-wiki | groq/openai/gpt-oss-120b | SHOP-31 | 100% | 100% | 100% | 0% | 0% | 40% | 0% | 9 |
| no-wiki | groq/openai/gpt-oss-120b | SHOP-45 | 100% | 100% | 100% | 0% | 0% | 40% | 0% | 9 |
| no-wiki | groq/openai/gpt-oss-120b | SHOP-52 | 100% | 100% | 100% | 0% | 0% | 50% | 0% | 9 |
| v1 | groq/openai/gpt-oss-120b | SHOP-12 | 100% | 100% | 100% | 100% | 100% | 75% | 0% | 9 |
| v1 | groq/openai/gpt-oss-120b | SHOP-20 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 11 |
| v1 | groq/openai/gpt-oss-120b | SHOP-31 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 6 |
| v1 | groq/openai/gpt-oss-120b | SHOP-45 | 100% | 100% | 100% | 100% | 100% | 80% | 0% | 6 |
| v1 | groq/openai/gpt-oss-120b | SHOP-52 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 8 |
| v2 | groq/openai/gpt-oss-120b | SHOP-12 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 16 |
| v2 | groq/openai/gpt-oss-120b | SHOP-20 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 10 |
| v2 | groq/openai/gpt-oss-120b | SHOP-31 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 8 |
| v2 | groq/openai/gpt-oss-120b | SHOP-45 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 9 |
| v2 | groq/openai/gpt-oss-120b | SHOP-52 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 13 |
