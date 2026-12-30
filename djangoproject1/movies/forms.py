from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from .models import Movie, MovieRating


class MovieForm(forms.ModelForm):
    class Meta:
        model = Movie
        fields = ['title', 'year', 'description', 'genre']
        labels = {
            'title': 'Title',
            'year': 'Production year',
            'description': 'Description',
            'genre': 'Genre',
        }


class RegistrationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ('username',)


class MovieRatingForm(forms.ModelForm):
    class Meta:
        model = MovieRating
        fields = ['score']
        labels = {'score': 'Your rating'}