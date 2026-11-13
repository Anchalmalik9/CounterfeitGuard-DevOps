from django.apps import AppConfig
from django.db.models.signals import post_migrate


def create_roles(sender, **kwargs):
    """Ensure user groups + permissions exist after every `migrate`."""
    from django.core.management import call_command

    call_command("setup_roles", verbosity=0)


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"
    verbose_name = "Core"

    def ready(self):
        # Connected to the last project app so all permissions already exist.
        post_migrate.connect(create_roles, dispatch_uid="cg_create_roles")
