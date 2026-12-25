# Driver Mobile Application — Workflows

## View assignments

1. `GET /api/v1/drivers/driver/assignments/`.
2. Returns assignments scoped to the authenticated driver.

## Accept an assignment

1. `POST /api/v1/drivers/driver/{id}/accept/`.
2. Requires `status="offered"` and assignment assigned to driver.
3. Sets `status="accepted"`, `responded_at`; if booking `status` in `requested`/`quoted`, sets booking `status="accepted"`.

## Reject an assignment

1. `POST /api/v1/drivers/driver/{id}/reject/`.
2. Requires `status="offered"`.
3. Sets `status="declined"`, `responded_at`, `ended_at`. No automatic reassignment.

## Start a trip

1. `POST /api/v1/trips/{id}/start/`.
2. Validates driver-trip ownership, booking `assigned`/`accepted`, accepted assignment.
3. Sets `trip.status="in_progress"`, `started_at`; activates assignment; records `TripStatusHistory`.

## Complete a trip

1. `POST /api/v1/trips/{id}/complete/`.
2. Requires `trip.status="in_progress"`.
3. Sets `trip.status="completed"`, `completed_at`; records `TripStatusHistory`.
