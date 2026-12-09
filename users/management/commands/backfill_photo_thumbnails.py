from django.core.management.base import BaseCommand, CommandError

from users.models import Photo
from users.services import photo_thumbnail


class Command(BaseCommand):
    help = 'Generate missing private thumbnails sequentially from their stored originals.'

    def handle(self, *args, **options):
        generated = failed = 0
        photos = Photo.objects.filter(thumbnail__isnull=True).order_by('pk')
        for photo in photos.iterator(chunk_size=100):
            try:
                photo_thumbnail(photo)
            except (OSError, ValueError):
                failed += 1
            else:
                generated += 1
        self.stdout.write(f'Thumbnails generated: {generated}. Unavailable originals: {failed}.')
        if failed:
            raise CommandError('Some thumbnails could not be generated. Retry after checking private storage.')
