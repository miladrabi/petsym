from django.core.management.base import BaseCommand

from core.services import get_active_batch_config, run_batch_for_config


class Command(BaseCommand):
    help = "Runs the nightly pre-visit batch using the active BatchConfig."

    def handle(self, *args, **options):
        config = get_active_batch_config()
        if not config:
            self.stdout.write(self.style.WARNING("No active BatchConfig found. Exiting."))
            return

        self.stdout.write(f"Running batch with config: {config}")
        run_batch_for_config(config)
        self.stdout.write(self.style.SUCCESS("Batch run completed."))
