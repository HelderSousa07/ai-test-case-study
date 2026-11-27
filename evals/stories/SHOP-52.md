# SHOP-52: Limit product quantities in the cart

As the ShopDemo team, we want reasonable limits on cart quantities
so that stock is shared fairly between customers.

## Acceptance Criteria
- A customer cannot add more than the allowed units of the same product.
- When a guest logs in, the guest cart is merged into the account cart without breaking the unit limit.
- A product that goes out of stock stays in the cart but cannot be bought.
