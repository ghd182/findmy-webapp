---
name: web-push-notifications
description: Background on the VAPID web push pipeline - subscriptions, the push service, and how NotificationService sends geofence, low battery and not-seen alerts. Load when changing notification logic or push setup.
user-invocable: false
---

# Knowledge Base: Web Push Notifications

## What are Web Push Notifications?

Web Push Notifications are messages sent from a web server to a user's browser, even when the user is not actively on the website. They are a powerful tool for re-engaging users with timely and relevant content.

This technology relies on a few key components:

1.  **Service Worker**: A JavaScript file that the browser runs in the background, separate from the web page. It's responsible for listening for and displaying incoming push messages.
2.  **Push Service**: A service provided by the browser vendor (e.g., Google, Mozilla, Apple) that acts as a middleman. The web server sends a message to the push service, and the push service delivers it to the correct browser.
3.  **Push Subscription**: An object containing a unique endpoint URL (from the push service) and authentication keys for a specific user and browser. The web application's frontend must ask the user for permission to send notifications and, if granted, generate this subscription object and send it to the backend server to be stored.
4.  **VAPID (Voluntary Application Server Identification)**: A security standard that allows the push service to verify that the push message is coming from a legitimate application server. It involves a public/private key pair.

## How are they used in this App?

The `findmy-multiuser` application uses web push notifications to send alerts to users about their devices.

According to the `README.md`, the backend can send alerts for:

- **Geofence Events**: When a device enters or leaves a predefined area.
- **Low Battery**: When a device's battery level drops below a user-configured threshold.
- **Device Not Seen**: When a device hasn't reported its location for a configurable amount of time.

The backend library used for this is `pywebpush`.

### The Flow

1.  **Frontend (Subscription)**:
    - In the settings page, the user clicks an "Enable Notifications" button.
    - The browser prompts the user for permission.
    - If permission is granted, the browser's push manager generates a `PushSubscription` object.
    - The frontend JavaScript sends this JSON object to a backend API endpoint (e.g., `/api/subscribe_push`).

2.  **Backend (Storage & Sending)**:
    - The Flask backend receives the subscription object and stores it in the database, associated with the logged-in user. The `VAPID_SEED` and `VAPID_CLAIMS_EMAIL` environment variables are used to configure the VAPID keys for `pywebpush`.
    - When an alert condition is met (e.g., during the periodic device fetch job), the backend logic retrieves the user's stored push subscription(s).
    - It then uses the `pywebpush` library to construct and send a push message to the endpoint URL contained in the subscription object.

### Example: Sending a Push Notification with `pywebpush`

Here is a simplified example of how the backend might send a notification.

```python
import json
from pywebpush import webpush, WebPushException

def send_notification(subscription_info, message_data):
    """
    Sends a push notification.
    
    :param subscription_info: The push subscription object (from the database).
    :param message_data: A dict containing the title, body, etc., for the notification.
    """
    try:
        webpush(
            subscription_info=subscription_info,
            data=json.dumps(message_data),
            vapid_private_key="path/to/your/private_key.pem",
            vapid_claims={"sub": "mailto:you@example.com"}
        )
        print("Push notification sent successfully.")
    except WebPushException as ex:
        print(f"Push notification failed: {ex}")
        # The exception can indicate that the subscription is expired,
        # in which case it should be deleted from the database.
```

The `subscription_info` would be a dictionary-like object retrieved from the database, and `message_data` would be a payload like `{'title': 'Low Battery', 'body': 'Your AirTag is at 15%.'}`.