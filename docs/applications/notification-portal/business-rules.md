# Notification Management Portal — Business Rules

1. Users can only read/update their own notifications.
2. Notification creation is a side effect of committed business events; failures are logged and do not roll back business state.
3. No external channel is claimed unless configured/verified.
4. Templates are static until dynamic template management is added.
5. Administration requires a confirmed platform-admin role.

## Rules requiring product confirmation

- Fare, commission, cancellation fees, refund approval, and verification/document rules.
- Assignment expiry/reassignment and offline driver handling.
- Notification channel/template/audience/retention rules.
- Platform-admin and dispatch role boundaries.
