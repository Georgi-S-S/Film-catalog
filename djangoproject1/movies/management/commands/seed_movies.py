from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from djangoproject1.movies.models import Genre, Movie


GENRE_NAMES = (
    'Action',
    'Adventure',
    'Animation',
    'Comedy',
    'Crime',
    'Drama',
    'Fantasy',
    'Horror',
    'Romance',
    'Science Fiction',
)
SAMPLE_TITLE_PREFIX = 'Sample Film '


class Command(BaseCommand):
    help = 'Add repeatable sample films for testing the catalog and its filters.'

    def add_arguments(self, parser):
        parser.add_argument('--count', type=int, default=1000, help='Number of sample films to create.')

    @transaction.atomic
    def handle(self, *args, **options):
        count = options['count']
        if count < 1:
            raise CommandError('--count must be at least 1.')

        genres = [Genre.objects.get_or_create(name=name)[0] for name in GENRE_NAMES]
        titles = [f'{SAMPLE_TITLE_PREFIX}{number:04d}' for number in range(1, count + 1)]
        existing_titles = set(
            Movie.objects.filter(title__startswith=SAMPLE_TITLE_PREFIX).values_list('title', flat=True)
        )
        new_movies = [
            Movie(
                title=title,
                year=1950 + ((number - 1) % 77),
                description=f'Sample catalog entry {number} for testing search and genre filters.',
                genre=genres[(number - 1) % len(genres)],
            )
            for number, title in enumerate(titles, start=1)
            if title not in existing_titles
        ]
        Movie.objects.bulk_create(new_movies, batch_size=500)

        self.stdout.write(self.style.SUCCESS(
            f'Added {len(new_movies)} sample films. The catalog now contains {Movie.objects.count()} films.'
        ))