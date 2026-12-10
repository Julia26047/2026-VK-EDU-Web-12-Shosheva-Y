from celery import shared_task
from django.core.cache import cache
from django.core.mail import send_mail
from django.conf import settings
from django.db.models import Count, Sum, Q, F
from django.db.models.functions import Coalesce
from django.utils import timezone
from datetime import timedelta

from .models import Tag, User, Question


@shared_task
def recalculate_popular_tags():
    three_months_ago = timezone.now() - timedelta(days=90)
    tags = list(
        Tag.objects.annotate(
            question_count=Count('questions', filter=Q(questions__created_at__gte=three_months_ago))
        )
        .filter(question_count__gt=0)
        .order_by('-question_count')[:10]
    )
    cache.set('popular_tags', tags, timeout=60 * 60 * 24)


@shared_task
def recalculate_best_members():
    from django.db.models import Subquery, OuterRef
    one_week_ago = timezone.now() - timedelta(days=7)

    q_likes_sub = Question.objects.filter(
        author=OuterRef('pk'),
        created_at__gte=one_week_ago
    ).values('author').annotate(
        total=Coalesce(Sum('likes__value'), 0)
    ).values('total')[:1]

    a_likes_sub = Answer.objects.filter(
        author=OuterRef('pk'),
        created_at__gte=one_week_ago
    ).values('author').annotate(
        total=Coalesce(Sum('likes__value'), 0)
    ).values('total')[:1]

    users = list(
        User.objects.annotate(
            q_likes=Coalesce(Subquery(q_likes_sub), 0),
            a_likes=Coalesce(Subquery(a_likes_sub), 0),
        )
        .annotate(total_likes=F('q_likes') + F('a_likes'))
        .filter(total_likes__gt=0)
        .order_by('-total_likes')[:10]
    )
    cache.set('best_members', users, timeout=60 * 60 * 24)


@shared_task
def notify_new_answer(question_id, answer_id, answer_text, author_username):
    from .centrifugo_utils import publish_to_centrifugo
    publish_to_centrifugo(f"question:{question_id}", {
        'answer_id': answer_id,
        'answer_text': answer_text[:200],
        'author_username': author_username
    })


@shared_task
def send_new_answer_email(question_id, answer_author_username):
    try:
        question = Question.objects.select_related('author').get(pk=question_id)
        recipient = question.author.email

        if not recipient:
            return

        subject = f'Новый ответ на ваш вопрос: {question.title}'
        message = f'Пользователь {answer_author_username} ответил на ваш вопрос.\n\nПосмотреть вопрос: http://127.0.0.1:8000/question/{question_id}/'

        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [recipient],
            fail_silently=False,
        )
    except Question.DoesNotExist:
        pass