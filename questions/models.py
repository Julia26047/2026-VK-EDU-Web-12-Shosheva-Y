from django.db import models
from django.contrib.auth.models import User
from django.db.models import Count
from django.urls import reverse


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
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True, verbose_name='Аватар')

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


class QuestionManager(models.Manager):
    def new(self):
        return (
            self.get_queryset()
            .filter(is_active=True)
            .select_related('author', 'author__profile')
            .prefetch_related('tags')
            .annotate(
                answers_count=Count('answers', distinct=True),
                likes_count=Count('likes', distinct=True),
            )
            .order_by('-created_at')
        )

    def hot(self):
        return (
            self.get_queryset()
            .filter(is_active=True)
            .select_related('author', 'author__profile')
            .prefetch_related('tags')
            .annotate(
                answers_count=Count('answers', distinct=True),
                likes_count=Count('likes', distinct=True),
            )
            .order_by('-likes_count', '-created_at')
        )

    def by_tag(self, tag_name):
        return self.new().filter(tags__name=tag_name).distinct()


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


class AnswerManager(models.Manager):
    def for_question(self, question):
        return (
            self.filter(question=question, is_active=True)
            .select_related('author', 'author__profile')
            .order_by('created_at')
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
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='question_likes', verbose_name='Пользователь'
    )
    question = models.ForeignKey(
        Question, on_delete=models.CASCADE, related_name='likes', verbose_name='Вопрос'
    )

    class Meta:
        unique_together = ('user', 'question')
        verbose_name = 'Лайк вопроса'
        verbose_name_plural = 'Лайки вопросов'


class AnswerLike(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='answer_likes', verbose_name='Пользователь'
    )
    answer = models.ForeignKey(
        Answer, on_delete=models.CASCADE, related_name='likes', verbose_name='Ответ'
    )

    class Meta:
        unique_together = ('user', 'answer')
        verbose_name = 'Лайк ответа'
        verbose_name_plural = 'Лайки ответов'
