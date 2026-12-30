from django.contrib.auth import login as auth_login
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied
from django.db.models import Avg, Count, F
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404, redirect, render
from .forms import MovieForm, MovieRatingForm, RegistrationForm
from .models import Genre, Movie, MovieRating, WatchlistEntry


def index(request):
    query = request.GET.get('q', '').strip()
    selected_title = request.GET.get('title', '').strip()
    selected_genre = request.GET.get('genre', '').strip()
    year_from = request.GET.get('year_from', '').strip()
    year_to = request.GET.get('year_to', '').strip()
    selected_sort = request.GET.get('sort', '').strip()
    year_error = ''
    movies = Movie.objects.select_related('genre').annotate(
        average_rating=Avg('ratings__score'),
        rating_count=Count('ratings'),
    )
    if query:
        movies = movies.filter(title__icontains=query)
    if selected_title:
        movies = movies.filter(title__iexact=selected_title)
    if selected_genre:
        try:
            selected_genre = int(selected_genre)
        except ValueError:
            selected_genre = ''
        else:
            movies = movies.filter(genre_id=selected_genre)

    parsed_years = {}
    current_year = timezone.localdate().year
    for field, value in (('year_from', year_from), ('year_to', year_to)):
        if value:
            try:
                year = int(value)
            except ValueError:
                year_error = f'Choose a production year between 1920 and {current_year}.'
                break
            if not 1920 <= year <= current_year:
                year_error = f'Choose a production year between 1920 and {current_year}.'
                break
            parsed_years[field] = year

    if not year_error and 'year_from' in parsed_years and 'year_to' in parsed_years:
        if parsed_years['year_from'] > parsed_years['year_to']:
            year_error = 'The starting year must be earlier than or equal to the ending year.'

    if not year_error:
        if 'year_from' in parsed_years:
            movies = movies.filter(year__gte=parsed_years['year_from'])
        if 'year_to' in parsed_years:
            movies = movies.filter(year__lte=parsed_years['year_to'])
    if selected_sort == 'rating':
        movies = movies.order_by(F('average_rating').desc(nulls_last=True), '-rating_count', 'title')
    else:
        selected_sort = ''

    genres = Genre.objects.order_by('name')
    movie_titles = Movie.objects.order_by('title').values_list('title', flat=True).distinct()
    watchlist_movie_ids = set()
    if request.user.is_authenticated:
        watchlist_movie_ids = set(
            WatchlistEntry.objects.filter(user=request.user).values_list('movie_id', flat=True)
        )
    return render(request, 'Index.html', {
        'movies': movies,
        'query': query,
        'selected_title': selected_title,
        'movie_titles': movie_titles,
        'genres': genres,
        'selected_genre': selected_genre,
        'year_from': year_from,
        'year_to': year_to,
        'year_error': year_error,
        'years': range(1920, current_year + 1),
        'selected_sort': selected_sort,
        'watchlist_movie_ids': watchlist_movie_ids,
    })


def movie_detail(request, id):
    movie = get_object_or_404(Movie.objects.select_related('genre'), id=id)
    return render(request, 'Movie_detail.html', movie_detail_context(movie, request.user))


def movie_detail_context(movie, user, rating_form=None):
    rating_data = movie.ratings.aggregate(average_rating=Avg('score'), rating_count=Count('id'))
    user_rating = movie.ratings.filter(user=user).first() if user.is_authenticated else None
    return {
        'movie': movie,
        'average_rating': rating_data['average_rating'],
        'rating_count': rating_data['rating_count'],
        'user_rating': user_rating,
        'rating_form': rating_form or MovieRatingForm(instance=user_rating),
        'is_in_watchlist': (
            movie.watchlist_entries.filter(user=user).exists() if user.is_authenticated else False
        ),
    }


def register(request):
    if request.user.is_authenticated:
        return redirect('index')
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            return redirect('index')
    else:
        form = RegistrationForm()
    return render(request, 'register.html', {'form': form})


@login_required
def watchlist(request):
    movies = Movie.objects.filter(watchlist_entries__user=request.user).select_related('genre').annotate(
        average_rating=Avg('ratings__score'),
        rating_count=Count('ratings'),
    )
    return render(request, 'watchlist.html', {'movies': movies})


@login_required
@require_POST
def toggle_watchlist(request, id):
    movie = get_object_or_404(Movie, id=id)
    entry, created = WatchlistEntry.objects.get_or_create(user=request.user, movie=movie)
    if not created:
        entry.delete()
    next_url = request.POST.get('next', '')
    if url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return redirect(next_url)
    return redirect('movie_detail', id=movie.id)


@login_required
@require_POST
def rate_movie(request, id):
    movie = get_object_or_404(Movie.objects.select_related('genre'), id=id)
    existing_rating = MovieRating.objects.filter(user=request.user, movie=movie).first()
    form = MovieRatingForm(request.POST, instance=existing_rating)
    if form.is_valid():
        rating = form.save(commit=False)
        rating.user = request.user
        rating.movie = movie
        rating.save()
        return redirect('movie_detail', id=movie.id)
    return render(request, 'Movie_detail.html', movie_detail_context(movie, request.user, form))


def genre_detail(request, id):
    genre = get_object_or_404(Genre, id=id)
    movies = Movie.objects.select_related('genre').filter(genre=genre)
    return render(request, 'genre_detail.html', {'genre': genre, 'movies': movies})


def genres_list(request):
    genres = Genre.objects.annotate(movie_count=Count('movie'))
    return render(request, 'genres_list.html', {'genres': genres})


@login_required
@permission_required('movies.add_movie', raise_exception=True)
def add_movie(request):
    if not request.user.is_staff:
        raise PermissionDenied
    if request.method == 'POST':
        form = MovieForm(request.POST)
        if form.is_valid():
            movie = form.save()
            return redirect('movie_detail', id=movie.id)
    else:
        form = MovieForm()
    return render(request, 'movie_form.html', {'form': form, 'is_edit': False})


@login_required
@permission_required('movies.change_movie', raise_exception=True)
def edit_movie(request, id):
    movie = get_object_or_404(Movie, id=id)
    if request.method == 'POST':
        form = MovieForm(request.POST, instance=movie)
        if form.is_valid():
            form.save()
            return redirect('movie_detail', id=movie.id)
    else:
        form = MovieForm(instance=movie)
    return render(request, 'movie_form.html', {'form': form, 'is_edit': True, 'movie': movie})


@login_required
@permission_required('movies.delete_movie', raise_exception=True)
def delete_movie(request, id):
    movie = get_object_or_404(Movie, id=id)
    if request.method == 'POST':
        movie.delete()
        return redirect('index')
    return render(request, 'movie_confirm_delete.html', {'movie': movie})