# Business Customer & Delivery Portal — Workflows

## Create a delivery request

1. `POST /api/v1/deliveries/delivery-requests/` with `booking` and delivery fields.
2. Backend validates the booking belongs to the authenticated customer.
3. Returns delivery request (`status="requested"`).

## View delivery requests

1. `GET /api/v1/deliveries/delivery-requests/`.
2. Returns only delivery requests for the authenticated customer's bookings.

## Update / cancel a delivery request

1. `PUT/PATCH` or `DELETE /api/v1/deliveries/delivery-requests/{id}/`.
2. Modification blocked when `status` is `delivered`/`failed`/`cancelled`.
3. Cancel allowed only when `status="requested"`.

## Not implemented

- Delivery evidence upload, business transaction records, business reporting.
