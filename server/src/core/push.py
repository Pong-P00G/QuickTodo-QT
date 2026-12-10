"""Firebase Cloud Messaging delivery for reminder pushes."""

import logging

import firebase_admin
from firebase_admin import messaging

logger = logging.getLogger(__name__)

# Tokens that will never become valid again; the caller clears them from devices.
INVALID_TOKEN_ERRORS = tuple(
    error
    for error in (
        getattr(messaging, "UnregisteredError", None),
        getattr(messaging, "SenderIdMismatchError", None),
    )
    if error is not None
)


def push_available() -> bool:
    """True once the Firebase Admin SDK has credentials to send with."""
    return bool(firebase_admin._apps)


def send_push_to_tokens(
    tokens: list[str],
    title: str,
    body: str,
    data: dict[str, str] | None = None,
) -> tuple[int, set[str]]:
    """Send one notification to every token.

    Returns ``(delivered, invalid_tokens)``. Transient failures are logged and
    retried by the caller on its next pass; invalid tokens are reported so they
    can be cleared instead of retried forever.
    """
    if not tokens or not push_available():
        return 0, set()

    delivered = 0
    invalid: set[str] = set()
    payload = data or {}

    # FCM accepts at most 500 tokens per multicast call.
    for start in range(0, len(tokens), 500):
        chunk = tokens[start : start + 500]
        messages = [
            messaging.Message(
                token=token,
                notification=messaging.Notification(title=title, body=body),
                data=payload,
            )
            for token in chunk
        ]
        try:
            response = messaging.send_each(messages)
        except Exception:
            logger.exception("FCM send failed for %d token(s)", len(chunk))
            continue

        for token, result in zip(chunk, response.responses):
            if result.success:
                delivered += 1
            elif INVALID_TOKEN_ERRORS and isinstance(result.exception, INVALID_TOKEN_ERRORS):
                invalid.add(token)
            else:
                logger.warning("FCM rejected a token: %s", result.exception)

    return delivered, invalid
