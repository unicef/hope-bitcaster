import logging

import pytest
from django.db.models.signals import post_delete, post_save
from factories import UserFactory, UserRoleFactory
from fakes import RecordingClient

from hope_bitcaster.client import get_hope_bitcaster_client
from hope_bitcaster.handlers import connect_user_role_signals

UID_SAVED = "hope_bitcaster.role_saved.testapp.userrole"
UID_DELETED = "hope_bitcaster.role_deleted.testapp.userrole"


@pytest.fixture
def connected_role_model(bitcaster_settings):
    bitcaster_settings.BITCASTER_USER_ROLE_MODEL = "testapp.UserRole"
    connect_user_role_signals()
    yield
    post_save.disconnect(dispatch_uid=UID_SAVED)
    post_delete.disconnect(dispatch_uid=UID_DELETED)


@pytest.mark.django_db
def test_role_save_syncs_user_on_commit(connected_role_model, django_capture_on_commit_callbacks):
    user = UserFactory()
    get_hope_bitcaster_client()
    sdk = RecordingClient.last()
    sdk.registered.clear()

    with django_capture_on_commit_callbacks(execute=True):
        UserRoleFactory(user=user)

    assert sdk.registered[-1]["username"] == user.username
    assert sdk.registered[-1]["custom_fields"] == {}


@pytest.mark.django_db
def test_role_delete_syncs_user_on_commit(connected_role_model, django_capture_on_commit_callbacks):
    user = UserFactory()
    role = UserRoleFactory(user=user)
    get_hope_bitcaster_client()
    sdk = RecordingClient.last()
    sdk.registered.clear()

    with django_capture_on_commit_callbacks(execute=True):
        role.delete()

    assert sdk.registered[-1]["username"] == user.username


@pytest.mark.django_db
def test_cascade_delete_does_not_reregister_user(
    connected_role_model,
    django_capture_on_commit_callbacks,
):
    user = UserFactory()
    UserRoleFactory(user=user)
    get_hope_bitcaster_client()
    sdk = RecordingClient.last()
    sdk.registered.clear()

    with django_capture_on_commit_callbacks(execute=True):
        user.delete()

    assert sdk.unregistered == [{"project": "project", "application": "app", "username": user.username}]
    assert sdk.registered == []


def test_invalid_role_model_logs_warning(settings, caplog):
    settings.BITCASTER_USER_ROLE_MODEL = "missing.Model"

    with caplog.at_level(logging.WARNING, logger="hope_bitcaster.handlers"):
        connect_user_role_signals()

    assert "cannot be resolved" in caplog.text
