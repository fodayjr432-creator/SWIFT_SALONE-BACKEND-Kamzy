# Delivery Management Portal — Business Rules

1. Delivery must reference a booking owned by the customer.
2. Only fleet owner/manager can assign; only assigned driver/ops can progress/complete.
3. Customers cannot pick up or mark delivered; customer blocked action returns 403.
4. Proof requires type and recipient name; storage path is optional metadata.
5. Delivery status changes through actions, not arbitrary PATCH.
6. Cancellation rules depend on current status and actor.

## Rules requiring product confirmation

- Fare, commission, cancellation fees, refund approval, and verification/document rules.
- Assignment expiry/reassignment and offline driver handling.
- Notification channel/template/audience/retention rules.
- Platform-admin and dispatch role boundaries.
