Story: SHOP-31

Express still shows up for PO Box. address: PO Box 1234, Austin, TX 78701. On the Shipping step I get Standard $5.99, Express $14.99 and Store pickup, and I could select Express and continue to Payment.
edge 131, staging

## Failed test case
Scenario: Express is hidden for a PO Box address
  Given my delivery address is a PO Box
  When I reach the Shipping step
  Then Express is not listed
  And Standard and Store pickup are listed
