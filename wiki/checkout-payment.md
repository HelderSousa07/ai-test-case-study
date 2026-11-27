# Checkout and payment

## Checkout steps
- Checkout has four steps, in order: Address, Shipping, Payment, Review.
- Guests can check out by giving an email address; no account is needed.
- The cart must have at least one in-stock product to start checkout.
- The order total is the products subtotal minus discount, plus shipping, plus tax.
- Tax is 8% of (products subtotal minus discount, plus shipping), rounded to the nearest cent.

## Payment methods
- Accepted methods: credit card, debit card and ShopDemo gift card.
- Card number, expiry date and CVV are required. Expired cards are rejected with "This card has expired".
- A gift card can be combined with one card; the gift card balance is used first.

## Payment failures
- A declined payment shows "Payment declined. Please try another method" and the order is not created.
- After 3 declined attempts on the same order, payment is blocked for 30 minutes.
- Stock is reserved only after payment succeeds. If a product sells out during payment, the order is not created and the customer goes back to the cart.

## Order confirmation
- On success the customer sees an order number in the format SD-<8 digits> and receives a confirmation email.
