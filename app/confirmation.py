from threading import Lock


_pending_confirmations = {}

_confirmation_lock = Lock()


def save_pending_confirmation(
    user_id: str,
    confirmation_id: str
):

    with _confirmation_lock:

        _pending_confirmations[user_id] = (
            confirmation_id
        )


def get_pending_confirmation(user_id: str):

    with _confirmation_lock:

        return _pending_confirmations.get(
            user_id
        )


def clear_pending_confirmation(user_id: str):

    with _confirmation_lock:

        _pending_confirmations.pop(
            user_id,
            None
        )


def consume_pending_confirmation(user_id: str):

    with _confirmation_lock:

        return _pending_confirmations.pop(
            user_id,
            None
        )


def is_explicit_confirmation(message: str):

    normalized = message.strip().lower().rstrip(".!")

    accepted_messages = {
        "yes",
        "confirm",
        "confirm order",
        "yes confirm",
        "yes place the order",
        "yes, place the order",
        "place the order"
    }

    return normalized in accepted_messages


def is_explicit_rejection(message: str):

    normalized = message.strip().lower().rstrip(".!")

    rejected_messages = {
        "no",
        "no thanks",
        "don't place the order",
        "do not place the order",
        "reject order",
        "cancel confirmation"
    }

    return normalized in rejected_messages