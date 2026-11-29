Story: SHOP-12

coupon SUMMER10 is accepted even tho it expired on nov 20. cart with 2x Basic Tee ($19.90 each), went to checkout, Review step, typed summer10 and hit Apply.
got green toast "Coupon applied" and total dropped from $39.80 to $35.82

network tab:
POST /api/coupons/apply -> 200 {"code":"SUMMER10","discount":0.10,"expires_at":"2026-11-20"}

tested on chrome 131 / windows 11, staging

## Failed test case
Scenario: Expired coupon is rejected at checkout
  Given I have products in the cart
  And the coupon "SUMMER10" expired yesterday
  When I apply "SUMMER10" at the Review step
  Then I see "This coupon has expired"
  And the order total does not change

## Attachments
- review-step.png
- network-apply.har
