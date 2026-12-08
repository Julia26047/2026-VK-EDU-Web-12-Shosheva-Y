from django.db import models
from django.contrib.auth.models import User
from django.db.models import Count, Sum, Q, OuterRef, Subquery, IntegerField
from django.db.models.functions import Coalesce
from django.urls import reverse

from .utils import unique_avatar_path


class DefaultModel(models.Model):
    is_active = models.BooleanField(default=True, verbose_name='Активно')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создано')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Обновлено')

    class Meta:
        abstract = True
        ordering = ['-created_at']


class Profile(DefaultModel):
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='profile', verbose_name='Пользователь'
    )
    avatar = models.ImageField(
        upload_to=unique_avatar_path,
        blank=True,
        null=True,
        verbose_name='Аватар'
    )

    class Meta(DefaultModel.Meta):
        verbose_name = 'Профиль'
        verbose_name_plural = 'Профили'

    def __str__(self):
        return f'Профиль {self.user.username}'


class Tag(DefaultModel):
    name = models.CharField(max_length=50, unique=True, verbose_name='Название')

    class Meta(DefaultModel.Meta):
        verbose_name = 'Тег'
        verbose_name_plural = 'Теги'

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('tag', args=[self.name])


def _answers_count_subquery():
    return Subquery(
        Answer.objects.filter(question=OuterRef('pk'), is_active=True)
        .values('question')
        .annotate(c=Count('pk'))
        .values('c'),
        output_field=IntegerField(),
    )


def _likes_sum_subquery():
    return Subquery(
        QuestionLike.objects.filter(question=OuterRef('pk'))
        .values('question')
        .annotate(s=Sum('value'))
        .values('s'),
        output_field=IntegerField(),
    )


def _user_vote_subquery(user_id):
    return Subquery(
        QuestionLike.objects.filter(question=OuterRef('pk'), user_id=user_id)
        .values('value')[:1],
        output_field=IntegerField(),
    )


class QuestionManager(models.Manager):
    def new(self):
        return (
            self.get_queryset()
            .filter(is_active=True)
            .select_related('author', 'author__profile')
            .prefetch_related('tags')
            .annotate(
                answers_count=Coalesce(_answers_count_subquery(), 0),
                likes_count=Coalesce(_likes_sum_subquery(), 0),
            )
            .order_by('-created_at')
        )

    def new_for_user(self, user_id):
        return (
            self.new()
            .annotate(user_vote=Coalesce(_user_vote_subquery(user_id), 0))
        )

    def hot(self):
        return (
            self.get_queryset()
            .filter(is_active=True)
            .select_related('author', 'author__profile')
            .prefetch_related('tags')
            .annotate(
                answers_count=Coalesce(_answers_count_subquery(), 0),
                likes_count=Coalesce(_likes_sum_subquery(), 0),
            )
            .order_by('-likes_count', '-created_at')
        )

    def hot_for_user(self, user_id):
        return (
            self.hot()
            .annotate(user_vote=Coalesce(_user_vote_subquery(user_id), 0))
        )

    def by_tag(self, tag_name):
        return self.new().filter(tags__name=tag_name).distinct()

    def by_tag_for_user(self, tag_name, user_id):
        return (
            self.by_tag(tag_name)
            .annotate(user_vote=Coalesce(_user_vote_subquery(user_id), 0))
        )


class Question(DefaultModel):
    title = models.CharField(max_length=255, verbose_name='Заголовок')
    text = models.TextField(verbose_name='Текст')
    author = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='questions', verbose_name='Автор'
    )
    tags = models.ManyToManyField(Tag, related_name='questions', verbose_name='Теги')

    objects = QuestionManager()

    class Meta(DefaultModel.Meta):
        verbose_name = 'Вопрос'
        verbose_name_plural = 'Вопросы'

    def get_absolute_url(self):
        return reverse('question', args=[self.pk])

    def __str__(self):
        return self.title


def _answer_likes_sum_subquery():
    return Subquery(
        AnswerLike.objects.filter(answer=OuterRef('pk'))
        .values('answer')
        .annotate(s=Sum('value'))
        .values('s'),
        output_field=IntegerField(),
    )


def _answer_user_vote_subquery(user_id):
    return Subquery(
        AnswerLike.objects.filter(answer=OuterRef('pk'), user_id=user_id)
        .values('value')[:1],
        output_field=IntegerField(),
    )


class AnswerManager(models.Manager):
    def for_question(self, question):
        return (
            self.filter(question=question, is_active=True)
            .select_related('author', 'author__profile')
            .annotate(likes_count=Coalesce(_answer_likes_sum_subquery(), 0))
            .order_by('created_at')
        )

    def for_question_for_user(self, question, user_id):
        return (
            self.for_question(question)
            .annotate(user_vote=Coalesce(_answer_user_vote_subquery(user_id), 0))
        )


class Answer(DefaultModel):
    question = models.ForeignKey(
        Question, on_delete=models.CASCADE, related_name='answers', verbose_name='Вопрос'
    )
    author = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='answers', verbose_name='Автор'
    )
    text = models.TextField(verbose_name='Текст')
    is_correct = models.BooleanField(default=False, verbose_name='Правильный ответ')

    objects = AnswerManager()

    class Meta(DefaultModel.Meta):
        verbose_name = 'Ответ'
        verbose_name_plural = 'Ответы'

    def __str__(self):
        return f'Ответ #{self.pk}'


class QuestionLike(models.Model):
    VALUE_CHOICES = [
        (1, 'Лайк'),
        (-1, 'Дизлайк'),
    ]
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='question_likes', verbose_name='Пользователь'
    )
    question = models.ForeignKey(
        Question, on_delete=models.CASCADE, related_name='likes', verbose_name='Вопрос'
    )
    value = models.SmallIntegerField(default=1, choices=VALUE_CHOICES, verbose_name='Оценка')

    class Meta:
        unique_together = ('user', 'question')
        verbose_name = 'Лайк вопроса'
        verbose_name_plural = 'Лайки вопросов'


class AnswerLike(models.Model):
    VALUE_CHOICES = [
        (1, 'Лайк'),
        (-1, 'Дизлайк'),
    ]
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='answer_likes', verbose_name='Пользователь'
    )
    answer = models.ForeignKey(
        Answer, on_delete=models.CASCADE, related_name='likes', verbose_name='Ответ'
    )
    value = models.SmallIntegerField(default=1, choices=VALUE_CHOICES, verbose_name='Оценка')

    class Meta:
        unique_together = ('user', 'answer')
        verbose_name = 'Лайк ответа'
        verbose_name_plural = 'Лайки ответов'