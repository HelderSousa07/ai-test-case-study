Story: SHOP-45

Order ORD-10482, mug arrived broken. requested return in My orders and picked reason "Arrived damaged". Refund summary says $33.91 but the mug was $39.90, it took $5.99 off for return shipping. damaged items should have free return shipping.
chrome 131 on macOS

## Failed test case
Scenario: Damaged product is refunded without return shipping
  Given I received an order with a damaged product of $39.90
  When I request a return with the reason "Arrived damaged"
  Then the refund summary shows $39.90
  And no return shipping is taken from the refund
