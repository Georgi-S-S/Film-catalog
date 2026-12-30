from django.apps import apps
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.staticfiles.finders import find
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from .models import Genre, Movie


class MoviePagesTests(TestCase):
    def setUp(self):
        self.genre = Genre.objects.create(name='Drama')
        self.movie = Movie.objects.create(
            title='A Test Movie',
            year=2026,
            description='A movie used to verify the catalog pages.',
            genre=self.genre,
        )

    def test_home_page_renders_movies(self):
        response = self.client.get('/')

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'Index.html')
        self.assertContains(response, self.movie.title)

    def test_genre_pages_render(self):
        list_response = self.client.get('/genres/')
        detail_response = self.client.get(f'/genre/{self.genre.id}/')

        self.assertEqual(list_response.status_code, 200)
        self.assertTemplateUsed(list_response, 'genres_list.html')
        self.assertEqual(detail_response.status_code, 200)
        self.assertTemplateUsed(detail_response, 'genre_detail.html')
        self.assertContains(detail_response, self.movie.title)

    def test_movie_and_form_pages_render(self):
        detail_response = self.client.get(f'/movie/{self.movie.id}/')
        add_response = self.client.get('/add/')
        edit_response = self.client.get(f'/movie/{self.movie.id}/edit/')
        delete_response = self.client.get(f'/movie/{self.movie.id}/delete/')
        login_response = self.client.get('/login/')

        self.assertEqual(detail_response.status_code, 200)
        self.assertTemplateUsed(detail_response, 'Movie_detail.html')
        self.assertEqual(login_response.status_code, 200)
        self.assertTemplateUsed(login_response, 'login.html')
        self.assertEqual(add_response.status_code, 302)
        self.assertEqual(add_response.url, '/login/?next=/add/')
        self.assertEqual(edit_response.status_code, 302)
        self.assertEqual(delete_response.status_code, 302)

    def test_add_only_user_can_add_but_cannot_edit_or_delete_films(self):
        user = get_user_model().objects.create_user(
            username='film-admin',
            password='safe-test-password',
            is_staff=True,
        )
        add_permission = Permission.objects.get(content_type__app_label='movies', codename='add_movie')
        user.user_permissions.add(add_permission)
        self.client.login(username='film-admin', password='safe-test-password')

        home_response = self.client.get('/')
        detail_response = self.client.get(f'/movie/{self.movie.id}/')
        add_response = self.client.get('/add/')
        create_response = self.client.post('/add/', {
            'title': 'Added by the film admin',
            'year': 2026,
            'description': 'A newly added film.',
            'genre': self.genre.id,
        })
        edit_response = self.client.post(f'/movie/{self.movie.id}/edit/', {
            'title': 'Changed title',
            'year': self.movie.year,
            'description': self.movie.description,
            'genre': self.genre.id,
        })
        delete_response = self.client.post(f'/movie/{self.movie.id}/delete/')

        self.assertContains(home_response, 'href="/add/"')
        self.assertNotContains(home_response, f'href="/movie/{self.movie.id}/edit/"')
        self.assertNotContains(detail_response, 'Edit film')
        self.assertNotContains(detail_response, 'Delete film')
        self.assertEqual(add_response.status_code, 200)
        self.assertTemplateUsed(add_response, 'movie_form.html')
        self.assertEqual(create_response.status_code, 302)
        self.assertEqual(self.client.get(f'/movie/{self.movie.id}/edit/').status_code, 403)
        self.assertEqual(self.client.get(f'/movie/{self.movie.id}/delete/').status_code, 403)
        self.assertEqual(edit_response.status_code, 403)
        self.assertEqual(delete_response.status_code, 403)
        self.assertEqual(Movie.objects.filter(title='Added by the film admin').count(), 1)
        self.movie.refresh_from_db()
        self.assertEqual(self.movie.title, 'A Test Movie')

    def test_logged_in_user_without_add_permission_cannot_add_films(self):
        get_user_model().objects.create_user(username='regular-user', password='safe-test-password')
        self.client.login(username='regular-user', password='safe-test-password')

        home_response = self.client.get('/')
        get_response = self.client.get('/add/')
        post_response = self.client.post('/add/', {
            'title': 'Unauthorized film',
            'year': 2026,
            'description': 'This should not be saved.',
            'genre': self.genre.id,
        })

        self.assertNotContains(home_response, 'href="/add/"')
        self.assertNotContains(home_response, 'href="/admin/"')
        self.assertEqual(get_response.status_code, 403)
        self.assertEqual(post_response.status_code, 403)
        self.assertFalse(Movie.objects.filter(title='Unauthorized film').exists())

    def test_non_staff_user_with_add_permission_cannot_add_films(self):
        user = get_user_model().objects.create_user(username='non-staff-admin', password='safe-test-password')
        add_permission = Permission.objects.get(content_type__app_label='movies', codename='add_movie')
        user.user_permissions.add(add_permission)
        self.client.login(username='non-staff-admin', password='safe-test-password')

        home_response = self.client.get('/')
        get_response = self.client.get('/add/')
        post_response = self.client.post('/add/', {
            'title': 'Unauthorized non-staff film',
            'year': 2026,
            'description': 'This should not be saved.',
            'genre': self.genre.id,
        })

        self.assertNotContains(home_response, 'href="/add/"')
        self.assertEqual(get_response.status_code, 403)
        self.assertEqual(post_response.status_code, 403)
        self.assertFalse(Movie.objects.filter(title='Unauthorized non-staff film').exists())

    def test_login_and_logout_work(self):
        get_user_model().objects.create_user(username='film-admin', password='safe-test-password')

        login_response = self.client.post('/login/', {
            'username': 'film-admin',
            'password': 'safe-test-password',
        })

        self.assertRedirects(login_response, '/')
        self.assertEqual(self.client.get('/add/').status_code, 403)
        logout_response = self.client.post('/logout/')

        self.assertRedirects(logout_response, '/')
        self.assertRedirects(self.client.get('/add/'), '/login/?next=/add/')

    def test_watchlist_link_is_visible_to_authenticated_users(self):
        get_user_model().objects.create_user(username='signed-in-user', password='safe-test-password')
        self.client.login(username='signed-in-user', password='safe-test-password')

        response = self.client.get('/')

        self.assertContains(response, 'href="/watchlist/">My watchlist</a>')

    def test_movie_cards_offer_watchlist_action_and_return_to_catalog(self):
        user = get_user_model().objects.create_user(username='watchlist-member', password='safe-test-password')
        self.client.force_login(user)
        return_url = f'/?genre={self.genre.id}'

        response = self.client.get(return_url)
        add_response = self.client.post(f'/watchlist/{self.movie.id}/toggle/', {'next': return_url})
        saved_response = self.client.get(return_url)

        self.assertContains(response, f'action="/watchlist/{self.movie.id}/toggle/"')
        self.assertContains(response, 'Add to watchlist')
        self.assertRedirects(add_response, return_url)
        self.assertContains(saved_response, 'Remove from watchlist')

    def test_guest_movie_card_links_to_login_to_save_film(self):
        response = self.client.get('/')

        self.assertContains(response, 'href="/login/?next=/"')
        self.assertContains(response, 'Add to watchlist')

    def test_superuser_can_open_admin_panel_from_site_navigation(self):
        get_user_model().objects.create_superuser(
            username='site-admin',
            email='site-admin@example.com',
            password='safe-test-password',
        )
        self.client.login(username='site-admin', password='safe-test-password')

        home_response = self.client.get('/')
        admin_response = self.client.get('/admin/')

        self.assertContains(home_response, 'href="/admin/"')
        self.assertEqual(admin_response.status_code, 200)

    def test_stylesheet_is_discoverable(self):
        self.assertIsNotNone(find('Style.css'))

    def test_search_results_can_be_filtered_by_genre(self):
        comedy = Genre.objects.create(name='Comedy')
        drama_movie = Movie.objects.create(
            title='Searchable Drama',
            year=2025,
            description='A drama matching the search.',
            genre=self.genre,
        )
        Movie.objects.create(
            title='Searchable Comedy',
            year=2025,
            description='A comedy matching the search.',
            genre=comedy,
        )

        response = self.client.get('/', {'q': 'Searchable', 'genre': self.genre.id})

        self.assertEqual(response.status_code, 200)
        self.assertEqual([movie.title for movie in response.context['movies']], [drama_movie.title])
        self.assertContains(response, 'name="genre"')

    def test_search_and_genre_can_be_filtered_by_inclusive_year_range(self):
        matching_titles = {'Range Film 2000', 'Range Film 2020'}
        for year in (1999, 2000, 2020, 2021):
            Movie.objects.create(
                title=f'Range Film {year}',
                year=year,
                description='A film for testing year filters.',
                genre=self.genre,
            )
        comedy = Genre.objects.create(name='Comedy')
        Movie.objects.create(
            title='Range Film 2010 Comedy',
            year=2010,
            description='A film that should not match the selected genre.',
            genre=comedy,
        )

        response = self.client.get('/', {
            'q': 'Range Film',
            'genre': self.genre.id,
            'year_from': '2000',
            'year_to': '2020',
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual({movie.title for movie in response.context['movies']}, matching_titles)
        self.assertContains(response, 'name="year_from"')
        self.assertContains(response, 'name="year_to"')

    def test_year_dropdowns_cover_1920_through_current_year(self):
        response = self.client.get('/')
        current_year = timezone.localdate().year

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['years'][0], 1920)
        self.assertEqual(response.context['years'][-1], current_year)
        self.assertContains(response, '<option value="1920">1920</option>', html=True)
        self.assertContains(response, f'<option value="{current_year}">{current_year}</option>', html=True)

    def test_title_dropdown_filters_to_selected_title(self):
        other_movie = Movie.objects.create(
            title='Another Test Movie',
            year=2025,
            description='Another catalog film.',
            genre=self.genre,
        )

        response = self.client.get('/', {'title': self.movie.title})

        self.assertEqual({movie.title for movie in response.context['movies']}, {self.movie.title})
        self.assertContains(response, f'<option value="{self.movie.title}" selected>{self.movie.title}</option>', html=True)
        self.assertIn(other_movie.title, response.context['movie_titles'])

    def test_year_filter_rejects_years_outside_dropdown_range(self):
        response = self.client.get('/', {'year_from': '1919'})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Choose a production year between 1920 and')
        self.assertContains(response, self.movie.title)

    def test_home_page_copy_is_in_english(self):
        response = self.client.get('/')

        self.assertContains(response, 'lang="en"')
        self.assertContains(response, 'Discover your next film')
        self.assertContains(response, 'Genres')

    def test_invalid_year_filter_shows_helpful_error(self):
        response = self.client.get('/', {'year_from': 'not-a-year', 'year_to': '2020'})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'Choose a production year between 1920 and {timezone.localdate().year}.')
        self.assertContains(response, self.movie.title)

    def test_reversed_year_range_shows_helpful_error(self):
        response = self.client.get('/', {'year_from': '2025', 'year_to': '2020'})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'The starting year must be earlier than or equal to the ending year.')
        self.assertContains(response, self.movie.title)

    def test_seed_movies_command_is_repeatable(self):
        call_command('seed_movies', count=12, verbosity=0)
        call_command('seed_movies', count=12, verbosity=0)

        self.assertEqual(Movie.objects.filter(title__startswith='Sample Film ').count(), 12)
        self.assertEqual(Genre.objects.count(), 10)


class MemberFeaturesTests(TestCase):
    def setUp(self):
        self.genre = Genre.objects.create(name='Drama')
        self.movie = Movie.objects.create(
            title='A Member Movie',
            year=2024,
            description='A film for member feature tests.',
            genre=self.genre,
        )

    def test_registration_creates_a_regular_signed_in_account(self):
        response = self.client.get('/register/')

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'register.html')
        response = self.client.post('/register/', {
            'username': 'new-member',
            'password1': 'Filmcat8',
            'password2': 'Filmcat8',
        })

        user = get_user_model().objects.get(username='new-member')
        self.assertRedirects(response, '/')
        self.assertFalse(user.is_staff)
        self.assertTrue('_auth_user_id' in self.client.session)

    def test_registration_requires_eight_characters_uppercase_and_number(self):
        for password in ('shortA1', 'filmcat8', 'Filmcat'):
            with self.subTest(password=password):
                response = self.client.post('/register/', {
                    'username': 'new-member',
                    'password1': password,
                    'password2': password,
                })

                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context['form'].errors)
                self.assertFalse(get_user_model().objects.filter(username='new-member').exists())

    def test_registration_rejects_mismatched_passwords(self):
        response = self.client.post('/register/', {
            'username': 'new-member',
            'password1': 'A-very-safe-pass-923!',
            'password2': 'A-different-pass-923!',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'The two password fields didn’t match.')
        self.assertFalse(get_user_model().objects.filter(username='new-member').exists())

    def test_watchlist_is_login_required_private_and_toggleable(self):
        user = get_user_model().objects.create_user(username='member-one', password='A-very-safe-pass-923!')
        other_user = get_user_model().objects.create_user(username='member-two', password='A-very-safe-pass-923!')
        other_movie = Movie.objects.create(
            title='Another Member Movie',
            year=2023,
            description='Belongs to another watchlist.',
            genre=self.genre,
        )
        self.assertRedirects(self.client.get('/watchlist/'), '/login/?next=/watchlist/')

        self.client.force_login(user)
        add_response = self.client.post(f'/watchlist/{self.movie.id}/toggle/')
        WatchlistEntry = apps.get_model('movies', 'WatchlistEntry')
        WatchlistEntry.objects.create(user=other_user, movie=other_movie)
        list_response = self.client.get('/watchlist/')

        self.assertRedirects(add_response, f'/movie/{self.movie.id}/')
        self.assertContains(list_response, self.movie.title)
        self.assertNotContains(list_response, other_movie.title)
        remove_response = self.client.post(f'/watchlist/{self.movie.id}/toggle/')
        self.assertRedirects(remove_response, f'/movie/{self.movie.id}/')
        self.assertFalse(WatchlistEntry.objects.filter(user=user, movie=self.movie).exists())

    def test_rating_is_login_required_bounded_and_updated_per_user(self):
        guest_response = self.client.post(f'/movie/{self.movie.id}/rate/', {'score': 8})
        self.assertRedirects(guest_response, f'/login/?next=/movie/{self.movie.id}/rate/')

        user = get_user_model().objects.create_user(username='reviewer', password='A-very-safe-pass-923!')
        self.client.force_login(user)
        response = self.client.post(f'/movie/{self.movie.id}/rate/', {'score': 8})
        MovieRating = apps.get_model('movies', 'MovieRating')

        self.assertRedirects(response, f'/movie/{self.movie.id}/')
        self.assertEqual(MovieRating.objects.get(user=user, movie=self.movie).score, 8)
        update_response = self.client.post(f'/movie/{self.movie.id}/rate/', {'score': 4})
        invalid_response = self.client.post(f'/movie/{self.movie.id}/rate/', {'score': 11})

        self.assertRedirects(update_response, f'/movie/{self.movie.id}/')
        self.assertEqual(MovieRating.objects.filter(user=user, movie=self.movie).count(), 1)
        self.assertEqual(MovieRating.objects.get(user=user, movie=self.movie).score, 4)
        self.assertEqual(invalid_response.status_code, 200)
        self.assertContains(invalid_response, 'Select a valid choice')

    def test_average_rating_and_top_rated_sort_are_public(self):
        lower_rated_movie = Movie.objects.create(
            title='Lower Rated Member Movie',
            year=2022,
            description='A movie with a lower audience score.',
            genre=self.genre,
        )
        first_user = get_user_model().objects.create_user(username='first-reviewer', password='A-very-safe-pass-923!')
        second_user = get_user_model().objects.create_user(username='second-reviewer', password='A-very-safe-pass-923!')
        MovieRating = apps.get_model('movies', 'MovieRating')
        MovieRating.objects.create(user=first_user, movie=self.movie, score=9)
        MovieRating.objects.create(user=second_user, movie=self.movie, score=7)
        MovieRating.objects.create(user=first_user, movie=lower_rated_movie, score=4)

        response = self.client.get('/', {'sort': 'rating', 'genre': self.genre.id})
        detail_response = self.client.get(f'/movie/{self.movie.id}/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context['movies']), [self.movie, lower_rated_movie])
        self.assertContains(response, '8.0 / 10')
        self.assertContains(detail_response, 'Average audience rating')
        self.assertContains(detail_response, '8.0 / 10')