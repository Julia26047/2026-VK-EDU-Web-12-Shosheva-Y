from django.core.cache import cache


def sidebar_data(request):
    popular_tags = cache.get('popular_tags')
    if popular_tags is None:
        from questions.tasks import recalculate_popular_tags
        recalculate_popular_tags()
        popular_tags = cache.get('popular_tags') or []

    best_members = cache.get('best_members')
    if best_members is None:
        from questions.tasks import recalculate_best_members
        recalculate_best_members()
        best_members = cache.get('best_members') or []

    return {
        'popular_tags': popular_tags,
        'best_members': best_members,
    }
