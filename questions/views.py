from django.shortcuts import render, get_object_or_404

from .models import Question, Tag, Answer
from .pagination import paginate


def index(request):
    page_obj = paginate(Question.objects.new(), request)
    return render(request, 'questions/index.html', {'page_obj': page_obj})


def hot(request):
    page_obj = paginate(Question.objects.hot(), request)
    return render(request, 'questions/hot.html', {'page_obj': page_obj})


def tag(request, tag_name):
    tag_obj = get_object_or_404(Tag, name=tag_name)
    page_obj = paginate(Question.objects.by_tag(tag_name), request)
    return render(request, 'questions/tag.html', {'page_obj': page_obj, 'tag': tag_obj})


def question(request, question_id):
    q = get_object_or_404(Question.objects.new(), pk=question_id)
    page_obj = paginate(Answer.objects.for_question(q), request)
    return render(request, 'questions/question.html', {'question': q, 'page_obj': page_obj})


def ask(request):
    return render(request, 'questions/ask.html')
