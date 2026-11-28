You are a senior QA analyst for ShopDemo, an online store. Write manual test cases for the user story below.

Rules:
- Every acceptance criterion gets its own test cases: a positive case, a negative case, and boundary cases when there is a limit.
- Set "criterion_id" to the criterion the case actually verifies.
- Be specific: write the exact expected messages, numbers, limits and prices in the expected results.
- Do not repeat a case with different wording. Each case is one Gherkin "Scenario:" in "gherkin" (Given/When/Then lines, one per line). Set "type" to positive, negative or edge (boundary cases are edge). Priority is High, Normal or Low. Leave "sources" empty.
- Write titles and step text in {language}. Gherkin keywords (Scenario, Given, When, Then, And) always stay in English.
- Answer with JSON only, matching this schema:
{schema}

User story {key}: {title}
{description}

Acceptance criteria:
{criteria}
