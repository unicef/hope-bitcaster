import logging
from typing import Any

from django.apps import apps
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import models, transaction
from django.db.models.signals import post_delete, post_save, pre_delete
from django.dispatch import receiver

from hope_bitcaster._deletion import mark_user_deleting, unmark_user_deleting
from hope_bitcaster.client import get_hope_bitcaster_client, get_user_identifier
from hope_bitcaster.tasks import sync_user

logger = logging.getLogger(__name__)


def _handle_user_role_changed(sender: type, instance: Any, **kwargs: Any) -> None:
    """Sync the related user after a role/tenancy row changes.

    The callback is deferred until the surrounding transaction commits.  When
    the role is being deleted because its user is being deleted, the user row
    is gone by then and ``sync_user`` becomes a no-op instead of recreating a
    membership for a deleted user.
    """
    user_id = getattr(instance, "user_id", None)
    if user_id is None:
        user = getattr(instance, "user", None)
        user_id = getattr(user, "pk", None)
    if user_id is not None:
        transaction.on_commit(lambda: sync_user(user_id))


def connect_user_role_signals(model: "str | type[models.Model] | None" = None) -> None:
    """Connect safe user sync handlers to a role/tenancy model.

    ``model`` may be a model class or an ``app_label.ModelName`` string.  When
    omitted, ``settings.BITCASTER_USER_ROLE_MODEL`` is used; leaving both unset
    disables automatic role synchronisation.
    """
    target: Any = model or getattr(settings, "BITCASTER_USER_ROLE_MODEL", None)
    if not target:
        return
    if isinstance(target, str):
        try:
            target = apps.get_model(target)
        except (LookupError, ValueError):
            logger.warning("Bitcaster user role model %r cannot be resolved; role sync disabled", target)
            return
    label = target._meta.label_lower
    receiver(post_save, sender=target, dispatch_uid=f"hope_bitcaster.role_saved.{label}")(_handle_user_role_changed)
    receiver(post_delete, sender=target, dispatch_uid=f"hope_bitcaster.role_deleted.{label}")(_handle_user_role_changed)


@receiver(post_save, sender=get_user_model())
def handle_user_saved(sender: type, instance: Any, **kwargs: Any) -> None:
    # A successful save proves the row exists; drop any marker left by an
    # aborted deletion.
    unmark_user_deleting(instance.pk)
    client = get_hope_bitcaster_client()
    if client is None:
        return
    client.register_user(instance)


@receiver(pre_delete, sender=get_user_model())
def handle_user_deleted(sender: type, instance: Any, **kwargs: Any) -> None:
    # Mark before any related post_delete signal runs, so a role hook that
    # calls sync_user() cannot re-register a user that is being removed.
    mark_user_deleting(instance.pk)
    client = get_hope_bitcaster_client()
    if client is None:
        return
    client.unregister_user(get_user_identifier(instance))


@receiver(post_delete, sender=get_user_model())
def handle_user_delete_finished(sender: type, instance: Any, **kwargs: Any) -> None:
    unmark_user_deleting(instance.pk)
