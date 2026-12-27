# Fleet Management Portal — Business Rules

1. Only owner/manager can create/update vehicles and create/release assignments.
2. A driver can have one active vehicle assignment; a vehicle can have one active driver.
3. Fleet write access is limited to companies the caller belongs to.
4. Assignment create requires the vehicle's company; booking/delivery assign uses the vehicle's organization.
5. Reports/audits are not exposed by an API.

## Rules requiring product confirmation

- Fare, commission, cancellation fees, refund approval, and verification/document rules.
- Assignment expiry/reassignment and offline driver handling.
- Notification channel/template/audience/retention rules.
- Platform-admin and dispatch role boundaries.
