from django.conf import settings
from django.db import models


class UserRole(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="test_roles")
    name = models.CharField(max_length=50, blank=True)

    class Meta:
        app_label = "testapp"

    def __str__(self) -> str:
        return f"{self.user} {self.name}"
