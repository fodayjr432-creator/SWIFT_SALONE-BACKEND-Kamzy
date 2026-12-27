# Delivery Management Portal — User Workflows

1. Customer creates a delivery from a booking with recipient/parcel metadata.
2. Fleet assigns driver/vehicle; driver accepts.
3. Driver picks up, moves in transit, completes with proof.
4. Customer/history views status and notifications; ops cancels before pickup.

## State transitions

Use the action endpoints; status changes are guarded and audited where applicable. See `functional-requirements.md` and `business-rules.md`.
