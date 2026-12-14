import threading
from typing import Any, cast

_state = threading.local()


def _deleting_ids() -> set[Any]:
    if not hasattr(_state, "ids"):
        _state.ids = set()
    return cast("set[Any]", _state.ids)


def mark_user_deleting(pk: Any) -> None:
    if pk is not None:
        _deleting_ids().add(pk)


def unmark_user_deleting(pk: Any) -> None:
    _deleting_ids().discard(pk)


def is_user_deleting(pk: Any) -> bool:
    if pk is None:
        return False
    try:
        return pk in _deleting_ids()
    except TypeError:
        return False
