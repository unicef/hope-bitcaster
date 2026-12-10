DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "testapp",
    "hope_bitcaster.apps.AppConfig",
]

MIGRATION_MODULES = {"testapp": None}

SECRET_KEY = "test-secret-key-not-for-production"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

BITCASTER_ENABLED = False
BITCASTER_BAE = ""
BITCASTER_CLIENT_CLASS = "bitcaster_sdk.async_client.AsyncClient"
BITCASTER_PROJECT_SLUG = "hope"
BITCASTER_APPLICATION_SLUG = "payment-gateway"
BITCASTER_USER_ADAPTER = None
BITCASTER_USER_ROLE_MODEL = None
BITCASTER_ASSIGN_TO_PREFERRED_CHANNEL = True
