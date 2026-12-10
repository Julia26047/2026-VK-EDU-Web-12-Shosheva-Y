import re
from django import forms
from django.db import transaction

from .models import Question, Answer, Tag


class AskForm(forms.ModelForm):
    tags = forms.CharField(
        label='Теги',
        required=False,
        help_text='Через запятую, не более 5 тегов.',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'python, django, web'
        })
    )

    class Meta:
        model = Question
        fields = ('title', 'text')
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Кратко опишите проблему',
                'maxlength': 255
            }),
            'text': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 6,
                'placeholder': 'Опишите подробнее',
                'maxlength': 2000
            }),
        }

    def __init__(self, *args, author=None, **kwargs):
        self.author = author
        super().__init__(*args, **kwargs)

    def clean_tags(self):
        raw = self.cleaned_data.get('tags', '').strip()
        if not raw:
            return []
        tag_names = [t.strip() for t in raw.split(',') if t.strip()]
        if len(tag_names) > 5:
            raise forms.ValidationError('Не более 5 тегов.')

        pattern = re.compile(r'^[a-zA-Zа-яА-ЯёЁ0-9_-]+$')
        for name in tag_names:
            if len(name) > 50:
                raise forms.ValidationError(f'Тег "{name}" слишком длинный (макс. 50 символов).')
            if not pattern.match(name):
                raise forms.ValidationError(
                    f'Тег "{name}" содержит недопустимые символы. '
                    'Разрешены только буквы, цифры, дефис и подчёркивание.'
                )
        return tag_names

    def save(self, commit=True):
        question = super().save(commit=False)
        if self.author is not None:
            question.author = self.author
        if commit:
            with transaction.atomic():
                question.save()
                for name in self.cleaned_data['tags']:
                    tag, _ = Tag.objects.get_or_create(name=name)
                    question.tags.add(tag)
        return question


class AnswerForm(forms.ModelForm):
    class Meta:
        model = Answer
        fields = ('text',)
        widgets = {
            'text': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Введите ответ...',
                'maxlength': 2000
            }),
        }

    def __init__(self, *args, author=None, question=None, **kwargs):
        self.author = author
        self.question = question
        super().__init__(*args, **kwargs)

    def save(self, commit=True):
        answer = super().save(commit=False)
        if self.author is not None:
            answer.author = self.author
        if self.question is not None:
            answer.question = self.question
        if commit:
            answer.save()
        return answer