# Evaluation report

5 stories. Duplicates: lower is better; everything else: higher is better. Invalid output scores 0 on every metric. API errors (outage, quota) are left out of the averages.

## Summary (average over stories)

| Prompt | Model | Valid format | Valid on 1st try | Criteria covered | Traceable sources | Expected sources | Expected facts | Duplicates | Cases | API errors |
|---|---|---|---|---|---|---|---|---|---|---|
| no-wiki | groq/openai/gpt-oss-120b | 100% | 100% | 100% | 0% | 0% | 37% | 0% | 42 | 0 |
| v1 | groq/openai/gpt-oss-120b | 100% | 100% | 100% | 100% | 100% | 88% | 0% | 35 | 0 |
| v2 | groq/openai/gpt-oss-120b | 100% | 100% | 100% | 100% | 100% | 96% | 0% | 55 | 0 |

## Per story

| Prompt | Model | Story | Valid format | Valid on 1st try | Criteria covered | Traceable sources | Expected sources | Expected facts | Duplicates | Cases |
|---|---|---|---|---|---|---|---|---|---|---|
| no-wiki | groq/openai/gpt-oss-120b | SHOP-12 | 100% | 100% | 100% | 0% | 0% | 40% | 0% | 6 |
| no-wiki | groq/openai/gpt-oss-120b | SHOP-20 | 100% | 100% | 100% | 0% | 0% | 67% | 0% | 9 |
| no-wiki | groq/openai/gpt-oss-120b | SHOP-31 | 100% | 100% | 100% | 0% | 0% | 40% | 0% | 9 |
| no-wiki | groq/openai/gpt-oss-120b | SHOP-45 | 100% | 100% | 100% | 0% | 0% | 40% | 0% | 9 |
| no-wiki | groq/openai/gpt-oss-120b | SHOP-52 | 100% | 100% | 100% | 0% | 0% | 0% | 0% | 9 |
| v1 | groq/openai/gpt-oss-120b | SHOP-12 | 100% | 100% | 100% | 100% | 100% | 80% | 0% | 8 |
| v1 | groq/openai/gpt-oss-120b | SHOP-20 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 6 |
| v1 | groq/openai/gpt-oss-120b | SHOP-31 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 6 |
| v1 | groq/openai/gpt-oss-120b | SHOP-45 | 100% | 100% | 100% | 100% | 100% | 60% | 0% | 6 |
| v1 | groq/openai/gpt-oss-120b | SHOP-52 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 9 |
| v2 | groq/openai/gpt-oss-120b | SHOP-12 | 100% | 100% | 100% | 100% | 100% | 80% | 0% | 9 |
| v2 | groq/openai/gpt-oss-120b | SHOP-20 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 9 |
| v2 | groq/openai/gpt-oss-120b | SHOP-31 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 9 |
| v2 | groq/openai/gpt-oss-120b | SHOP-45 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 9 |
| v2 | groq/openai/gpt-oss-120b | SHOP-52 | 100% | 100% | 100% | 100% | 100% | 100% | 0% | 19 |
