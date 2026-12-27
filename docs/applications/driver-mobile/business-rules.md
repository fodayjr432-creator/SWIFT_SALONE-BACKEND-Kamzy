# Driver Mobile Application — Business Rules

1. Only assigned drivers can accept/reject an offer; only offered assignments can be accepted/rejected.
2. Trip start requires driver assignment, not_started trip, accepted/assigned booking, and an accepted assignment; trip complete requires in_progress.
3. Availability is self-service; verification/approval is not self-service.
4. Location updates are validated and scoped to the driver's own profile.
5. Earnings/payout rules are not invented; payment settlement is by driver/ops for completed bookings.

## Rules requiring product confirmation

- Fare, commission, cancellation fees, refund approval, and verification/document rules.
- Assignment expiry/reassignment and offline driver handling.
- Notification channel/template/audience/retention rules.
- Platform-admin and dispatch role boundaries.
