from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

urlpatterns = [
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('register/', views.register, name='register'),
    path('watchlist/', views.watchlist, name='watchlist'),
    path('watchlist/<int:id>/toggle/', views.toggle_watchlist, name='toggle_watchlist'),
    path('', views.index, name='index'),
    path('movie/<int:id>/', views.movie_detail, name='movie_detail'),
    path('movie/<int:id>/rate/', views.rate_movie, name='rate_movie'),
    path('genre/<int:id>/', views.genre_detail, name='genre_detail'),
    path('genres/', views.genres_list, name='genres_list'),
    path('add/', views.add_movie, name='add_movie'),
    path('movie/<int:id>/edit/', views.edit_movie, name='edit_movie'),
    path('movie/<int:id>/delete/', views.delete_movie, name='delete_movie'),
]