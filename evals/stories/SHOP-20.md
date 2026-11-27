# SHOP-20: Lock the account after repeated failed logins

As a ShopDemo customer, I want my account protected against password guessing
so that nobody can break in by trying many passwords.

## Acceptance Criteria
- A wrong email or password shows a generic error that does not say which one is wrong.
- The account is locked for a while after too many failed attempts in a row.
- A successful login resets the failed-attempt counter.
