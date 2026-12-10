from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Q
from django.db.models.functions import Coalesce
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST

from .forms import AskForm, AnswerForm
from .models import Question, Tag, Answer, QuestionLike, AnswerLike
from .pagination import paginate
from .tasks import notify_new_answer, send_new_answer_email
from .centrifugo_utils import generate_connection_token


def index(request):
    if request.user.is_authenticated:
        page_obj = paginate(Question.objects.new_for_user(request.user.id), request)
    else:
        page_obj = paginate(Question.objects.new(), request)
    return render(request, 'questions/index.html', {'page_obj': page_obj})


def hot(request):
    if request.user.is_authenticated:
        page_obj = paginate(Question.objects.hot_for_user(request.user.id), request)
    else:
        page_obj = paginate(Question.objects.hot(), request)
    return render(request, 'questions/hot.html', {'page_obj': page_obj})


def tag(request, tag_name):
    tag_obj = get_object_or_404(Tag, name=tag_name)
    if request.user.is_authenticated:
        page_obj = paginate(Question.objects.by_tag_for_user(tag_name, request.user.id), request)
    else:
        page_obj = paginate(Question.objects.by_tag(tag_name), request)
    return render(request, 'questions/tag.html', {'page_obj': page_obj, 'tag': tag_obj})


def question(request, question_id):
    if request.user.is_authenticated:
        q = get_object_or_404(Question.objects.new_for_user(request.user.id), pk=question_id)
        page_obj = paginate(Answer.objects.for_question_for_user(q, request.user.id), request)
    else:
        q = get_object_or_404(Question.objects.new(), pk=question_id)
        page_obj = paginate(Answer.objects.for_question(q), request)

    answer_form = AnswerForm()

    if request.method == 'POST':
        if request.user.is_authenticated:
            answer_form = AnswerForm(request.POST, author=request.user, question=q)
            if answer_form.is_valid():
                answer = answer_form.save()
                notify_new_answer.delay(q.pk, answer.pk, answer.text, answer.author.username)
                if answer.author != q.author:
                    send_new_answer_email.delay(q.pk, answer.author.username)
                total = Answer.objects.for_question(q).count()
                per_page = page_obj.paginator.per_page
                last_page = (total + per_page - 1) // per_page
                return redirect(f'/question/{q.pk}/?page={last_page}#answer-{answer.pk}')
        else:
            return redirect(f'/login/?next=/question/{q.pk}/')

    return render(request, 'questions/question.html', {
        'question': q,
        'page_obj': page_obj,
        'answer_form': answer_form,
    })


@login_required
def ask(request):
    if request.method == 'POST':
        form = AskForm(request.POST, author=request.user)
        if form.is_valid():
            q = form.save()
            return redirect('question', question_id=q.pk)
    else:
        form = AskForm()
    return render(request, 'questions/ask.html', {'form': form})


@require_POST
def like_question(request, question_id):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Требуется авторизация'}, status=401)
    question = get_object_or_404(Question, pk=question_id)
    try:
        value = int(request.POST.get('value', 1))
    except (TypeError, ValueError):
        return JsonResponse({'error': 'Неверное значение'}, status=400)
    if value not in (1, -1):
        return JsonResponse({'error': 'Неверное значение'}, status=400)

    like, created = QuestionLike.objects.get_or_create(
        user=request.user, question=question, defaults={'value': value}
    )
    if not created:
        if like.value == value:
            like.delete()
            user_vote = 0
        else:
            like.value = value
            like.save()
            user_vote = value
    else:
        user_vote = value

    new_score = Question.objects.filter(pk=question_id).annotate(
        likes_count=Coalesce(Sum('likes__value'), 0)
    ).values_list('likes_count', flat=True).first()
    return JsonResponse({'score': new_score, 'user_vote': user_vote})


@require_POST
def like_answer(request, answer_id):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Требуется авторизация'}, status=401)
    answer = get_object_or_404(Answer, pk=answer_id)
    try:
        value = int(request.POST.get('value', 1))
    except (TypeError, ValueError):
        return JsonResponse({'error': 'Неверное значение'}, status=400)
    if value not in (1, -1):
        return JsonResponse({'error': 'Неверное значение'}, status=400)

    like, created = AnswerLike.objects.get_or_create(
        user=request.user, answer=answer, defaults={'value': value}
    )
    if not created:
        if like.value == value:
            like.delete()
            user_vote = 0
        else:
            like.value = value
            like.save()
            user_vote = value
    else:
        user_vote = value

    new_score = Answer.objects.filter(pk=answer_id).annotate(
        likes_count=Coalesce(Sum('likes__value'), 0)
    ).values_list('likes_count', flat=True).first()
    return JsonResponse({'score': new_score, 'user_vote': user_vote})


@require_POST
def set_correct_answer(request, question_id, answer_id):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Требуется авторизация'}, status=401)
    question = get_object_or_404(Question, pk=question_id)
    if question.author != request.user:
        return JsonResponse({'error': 'Только автор вопроса может отметить правильный ответ'}, status=403)
    answer = get_object_or_404(Answer, pk=answer_id, question=question)
    Answer.objects.filter(question=question).update(is_correct=False)
    answer.is_correct = True
    answer.save()
    return JsonResponse({'success': True, 'answer_id': answer.pk})


@login_required
def centrifugo_token(request):
    token = generate_connection_token(request.user.id)
    return JsonResponse({'token': token})


def search(request):
    query = request.GET.get('q', '').strip()
    page_obj = None
    if query:
        questions_qs = Question.objects.filter(
            Q(title__icontains=query) | Q(text__icontains=query)
        ).order_by('-created_at')
        page_obj = paginate(questions_qs, request)
    return render(request, 'questions/search.html', {'page_obj': page_obj, 'query': query})
