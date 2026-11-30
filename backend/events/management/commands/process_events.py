from django.core.management.base import BaseCommand

from events.services import drain_outbox


class Command(BaseCommand):
    help = "Drain pending outbox events through the subscriber pipeline."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=100)

    def handle(self, *args, **options):
        summary = drain_outbox(limit=options["limit"])
        self.stdout.write(
            self.style.SUCCESS(
                f"Outbox drained — processed: {summary['processed']}, failed: {summary['failed']}"
            )
        )
