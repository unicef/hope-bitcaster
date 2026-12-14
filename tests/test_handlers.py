import pytest
from django.contrib.auth import get_user_model
from django.db.models.signals import post_delete, post_save
from factories import UserFactory, UserRoleFactory
from fakes import RecordingClient
from testapp.models import UserRole

from hope_bitcaster import sync_user
from hope_bitcaster._deletion import is_user_deleting, mark_user_deleting
from hope_bitcaster.client import get_hope_bitcaster_client


@pytest.fixture
def manual_role_sync():
    """The role/tenancy hook documented before the deletion guard existed."""

    def on_user_role_changed(sender, instance, **kwargs):
        sync_user(instance.user_id)

    post_save.connect(on_user_role_changed, sender=UserRole, dispatch_uid="tests.role_saved", weak=False)
    post_delete.connect(on_user_role_changed, sender=UserRole, dispatch_uid="tests.role_deleted", weak=False)
    yield
    post_save.disconnect(dispatch_uid="tests.role_saved")
    post_delete.disconnect(dispatch_uid="tests.role_deleted")


@pytest.mark.django_db
def test_user_save_registers_user(bitcaster_settings):
    user = get_user_model().objects.create_user(username="signaluser", email="signal@example.com", password="pass")

    assert [call["username"] for call in RecordingClient.last().registered] == [user.username]


@pytest.mark.django_db
def test_user_delete_unregisters_user(bitcaster_settings):
    user = UserFactory()
    username = user.username

    user.delete()

    assert RecordingClient.last().unregistered == [{"project": "project", "application": "app", "username": username}]


@pytest.mark.django_db
def test_user_delete_does_not_reregister_through_role_hook(bitcaster_settings, manual_role_sync):
    user = UserFactory()
    UserRoleFactory(user=user)
    sdk = RecordingClient.last()
    sdk.registered.clear()

    user.delete()

    assert sdk.unregistered == [{"project": "project", "application": "app", "username": user.username}]
    assert sdk.registered == []


@pytest.mark.django_db
def test_bulk_delete_unregisters_users_without_reregistering(bitcaster_settings, manual_role_sync):
    users = []
    for _ in range(2):
        user = UserFactory()
        UserRoleFactory(user=user)
        users.append(user)
    get_hope_bitcaster_client()
    sdk = RecordingClient.last()
    sdk.registered.clear()

    get_user_model().objects.filter(pk__in=[user.pk for user in users]).delete()

    assert {call["username"] for call in sdk.unregistered} == {user.username for user in users}
    assert sdk.registered == []


@pytest.mark.django_db
def test_user_save_clears_stale_deletion_marker(bitcaster_settings):
    user = UserFactory()
    mark_user_deleting(user.pk)
    assert is_user_deleting(user.pk)

    user.save()

    assert not is_user_deleting(user.pk)
    assert RecordingClient.last().registered[-1]["username"] == user.username


@pytest.mark.django_db
def test_user_handlers_are_no_ops_when_bitcaster_disabled(settings):
    settings.BITCASTER_ENABLED = False

    user = get_user_model().objects.create_user(username="noop-save", email="noop@example.com", password="pass")
    user.delete()

    assert RecordingClient.instances == []
