from collections import deque
from threading import Lock

from google.genai import types


MAX_HISTORY = 12

_conversations = {}

_memory_lock = Lock()


def get_history(user_id: str):

    with _memory_lock:

        return list(
            _conversations.get(user_id, [])
        )


def save_conversation(
    user_id: str,
    user_message: str,
    assistant_message: str
):

    with _memory_lock:

        if user_id not in _conversations:

            _conversations[user_id] = deque(
                maxlen=MAX_HISTORY
            )

        _conversations[user_id].append(
            types.Content(
                role="user",
                parts=[
                    types.Part(text=user_message)
                ]
            )
        )

        _conversations[user_id].append(
            types.Content(
                role="model",
                parts=[
                    types.Part(text=assistant_message)
                ]
            )
        )


def clear_history(user_id: str):

    with _memory_lock:

        _conversations.pop(user_id, None)