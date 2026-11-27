# Accounts and login

ShopDemo customers can browse as guests, but need an account to see order history and to request returns.

## Registration
- The email address must be unique. Registering with an email already in use shows "An account with this email already exists".
- Passwords must have 8 to 64 characters, with at least one letter and one digit.
- The account is active right away; a welcome email is sent (see Notifications).

## Login
- Login uses email and password. The email is case-insensitive.
- A wrong email or password shows "Invalid email or password", without saying which one is wrong.
- After 5 failed attempts in a row, the account is locked for 15 minutes and shows "Too many attempts. Try again in 15 minutes".
- A successful login resets the failed-attempt counter.
- Sessions expire after 30 days, or after 2 hours without activity if "Remember me" is not checked.

## Password reset
- "Forgot password" always shows "If the email exists, we sent a reset link", even when the email is not registered.
- The reset link is valid for 30 minutes and can be used only once.
- After a reset, all other sessions of that account are signed out.
