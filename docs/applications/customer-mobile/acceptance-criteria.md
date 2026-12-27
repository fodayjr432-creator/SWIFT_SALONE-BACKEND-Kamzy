# Customer Mobile Application — Acceptance Criteria

1. A customer can register/sign in, update profile, save an address, and create a booking that persists with stops.
2. A fleet-assigned driver accepts; the customer sees assignment/accepted notifications and booking status.
3. A customer can cancel a cancellable booking and the assignment is cancelled with audit/notification.
4. A customer can view payment history, request a refund within the remaining amount, and cannot settle cash themselves.
5. A customer can read/mark notifications and sees unread counts correctly.
6. Cross-user access returns 403/404; no other customer's data leaks.

## Exit condition

Acceptance requires the criteria above plus live schema/auth/provider verification where applicable. Do not mark readiness while critical criteria remain unverified.
