# Customer Mobile Application — Business Rules

1. Customers can access only their own profiles, addresses, bookings, trips, payments, and notifications.
2. Booking fares, references, customer, and status are server-owned/read-only.
3. Cancellation is blocked for completed/cancelled trips and for in-progress state unless the product rule is confirmed.
4. Cash settlement is performed by the assigned driver or fleet owner/manager after completion; customers do not self-settle.
5. Refunds start as requests; approval/settlement is not automatic.
6. Notifications are user-scoped; a user cannot read another user's notification.

## Rules requiring product confirmation

- Fare, commission, cancellation fees, refund approval, and verification/document rules.
- Assignment expiry/reassignment and offline driver handling.
- Notification channel/template/audience/retention rules.
- Platform-admin and dispatch role boundaries.
