# Customer Mobile Application — Workflows

## Create a booking

1. Customer authenticates via Supabase; obtains Bearer JWT.
2. `POST /api/v1/bookings/` with `service_type`, `pickup_address`, `destination_address`, optional coordinates/`scheduled_for`/`notes`/`stops`.
3. Backend resolves `customer` from authenticated profile; creates booking `status="requested"`.
4. Returns booking representation.

## Cancel a booking

1. `POST /api/v1/bookings/{id}/cancel/`.
2. Blocked if `status` is `completed` or `cancelled`.
3. Sets `status="cancelled"`.

## Create a delivery request

1. `POST /api/v1/deliveries/delivery-requests/` with `booking` and delivery fields.
2. Backend validates the booking belongs to the authenticated customer.
3. Returns delivery request.

## View own bookings / delivery requests

1. `GET /api/v1/bookings/` or `GET /api/v1/deliveries/delivery-requests/`.
2. Returns only records owned by the authenticated customer.
