Story: SHOP-12

went to checkout with 2 items, typed SUMMER10 that expired yesterday and clicked apply.
it said "Coupon applied" and the total went down 10%!! should say expired.
console: POST /api/coupons/apply 200 {"discount": 0.1}
chrome 131 on windows

## Failed test case
Scenario: Expired coupon is rejected
  Given I have items in the cart
  When I apply an expired coupon
  Then I see "This coupon has expired"

## Attachments
- checkout.png
- console.log
