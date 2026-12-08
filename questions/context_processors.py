from .models import Tag


def popular_tags(request):
    return {'popular_tags': Tag.objects.filter(is_active=True).order_by('-created_at')[:5]}
