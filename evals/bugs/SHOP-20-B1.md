Story: SHOP-20

a conta nao bloqueia. usei qa.lock@shopdemo.test e errei a senha 7 vezes seguidas, na 6a e na 7a continuou aparecendo "Invalid email or password" e na 8a tentativa com a senha certa entrou normal.
o log do backend mostra failed_attempts=7 locked=false
safari no iphone 15, ios 18

## Failed test case
Scenario: Account is locked after 5 failed attempts
  Given I have an account
  When I enter a wrong password 5 times in a row
  And I try to log in again
  Then I see "Too many attempts. Try again in 15 minutes"
