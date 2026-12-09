from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.utils.http import url_has_allowed_host_and_scheme

from questions.models import Profile
from .forms import LoginForm, SignupForm, ProfileForm


def _safe_next_url(request, next_url):
    if not next_url:
        return None
    if next_url.startswith('/'):
        if url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
            return next_url
    return None


def login_view(request):
    if request.user.is_authenticated:
        return redirect('index')

    next_url = request.GET.get('next') or request.POST.get('next')

    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            safe = _safe_next_url(request, next_url)
            return redirect(safe or 'index')
    else:
        form = LoginForm()

    return render(request, 'core/login.html', {'form': form, 'next': next_url or ''})


def signup_view(request):
    if request.user.is_authenticated:
        return redirect('index')

    if request.method == 'POST':
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('index')
    else:
        form = SignupForm()

    return render(request, 'core/signup.html', {'form': form})


def logout_view(request):
    if request.method == 'POST':
        logout(request)
    return redirect(request.META.get('HTTP_REFERER', 'index'))


@login_required
def profile_view(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            return redirect('core:profile')
    else:
        form = ProfileForm(instance=profile)

    return render(request, 'core/profile.html', {'form': form})

