TEMPLATE_CATALOG = {
    "booking.created": {
        "category": "booking",
        "title": "Booking request received",
        "message": "Your booking request has been received and is being matched to a driver.",
    },
    "booking.accepted": {
        "category": "booking",
        "title": "Driver accepted your booking",
        "message": "A driver has accepted your booking. Track the trip from the app.",
    },
    "booking.assigned": {
        "category": "booking",
        "title": "Driver assigned",
        "message": "A driver has been assigned to your booking. Wait for acceptance.",
    },
    "booking.cancelled": {
        "category": "booking",
        "title": "Booking cancelled",
        "message": "Your booking has been cancelled.",
    },
    "assignment.offered": {
        "category": "driver",
        "title": "New booking offer",
        "message": "You have a new booking offer. Accept or reject it before it expires.",
    },
    "trip.started": {
        "category": "trip",
        "title": "Trip started",
        "message": "Your trip has started. Share your live location with your contact.",
    },
    "trip.completed": {
        "category": "trip",
        "title": "Trip completed",
        "message": "Your trip is complete. Thank you for using Swift Salone.",
    },
    "payment.verified": {
        "category": "payment",
        "title": "Payment recorded",
        "message": "Your payment has been recorded. Keep this reference for your records.",
    },
    "delivery.picked_up": {
        "category": "delivery",
        "title": "Parcel collected",
        "message": "Your delivery has been collected and is on its way.",
    },
    "delivery.delivered": {
        "category": "delivery",
        "title": "Delivery completed",
        "message": "Your delivery has been completed. Thank you for using Swift Salone.",
    },
}


def render_template(key, context=None):
    spec = TEMPLATE_CATALOG.get(key)
    if spec is None:
        raise KeyError(key)
    title = spec["title"]
    message = spec["message"]
    for name, value in (context or {}).items():
        title = title.replace("{" + name + "}", str(value))
        message = message.replace("{" + name + "}", str(value))
    return title, message