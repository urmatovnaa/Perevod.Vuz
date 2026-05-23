from django.core.exceptions import ValidationError
from django.db.models.signals import pre_save
from django.dispatch import receiver

from apps.users.models import User
from apps.users.validators import validate_user_role_profiles


@receiver(pre_save, sender=User)
def validate_user_before_save(sender, instance: User, **kwargs):
    """Согласованность роли и профилей при сохранении (в т.ч. из Django Admin)."""
    try:
        validate_user_role_profiles(instance)
    except ValidationError:
        raise
