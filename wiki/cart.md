# Shopping cart

## Adding products
- A customer can add at most 10 units of the same product. Trying to add more shows "Maximum 10 units per product".
- The cart holds at most 50 different products.
- Quantity cannot exceed available stock; the quantity selector stops at the stock level.

## Cart persistence
- For logged-in customers, the cart is saved for 30 days and synced across devices.
- For guests, the cart is kept in the browser for 7 days.
- When a guest logs in, the guest cart is merged into the account cart. If the same product is in both, quantities are added, capped at 10.

## Prices and stock changes
- Prices in the cart always reflect the current catalog price.
- If a price changes after a product was added, the cart shows "Price updated" next to that product.
- If a product goes out of stock, it stays in the cart marked "Out of stock" and is excluded from checkout.
