from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.db.models import Count
from .models import Category, Question, SurveyTemplate, SurveyTemplateQuestion, SurveyInstance, Response, Answer
from django.http import JsonResponse, HttpRequest, HttpResponse
import random
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.db.models import Avg
from django.db.models.functions import TruncDate


def home(request: HttpRequest) -> HttpResponse:
    categories = Category.objects.annotate(num_questions=Count('questions')).order_by('name')
    return render(request, 'surveys/home.html', {'categories': categories})


def signup(request: HttpRequest) -> HttpResponse:
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('surveys:home')
    else:
        form = UserCreationForm()
    return render(request, 'surveys/auth_signup.html', {'form': form})


def signin(request: HttpRequest) -> HttpResponse:
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect('surveys:home')
    else:
        form = AuthenticationForm(request)
    return render(request, 'surveys/auth_signin.html', {'form': form})


@login_required
def question_bank(request: HttpRequest) -> HttpResponse:
    qs = Question.objects.select_related('category').order_by('-created_at')
    return render(request, 'surveys/question_bank.html', {'questions': qs, 'categories': Category.objects.all()})


@login_required
def template_builder(request: HttpRequest) -> HttpResponse:
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        if not title:
            return render(request, 'surveys/template_builder.html', {'error': '标题必填'})
        template = SurveyTemplate.objects.create(title=title, description=description, created_by=request.user)
        # initial empty template
        return redirect('surveys:template_edit', template_id=template.id)
    return render(request, 'surveys/template_builder.html')


@login_required
def template_edit(request: HttpRequest, template_id: int) -> HttpResponse:
    template = get_object_or_404(SurveyTemplate, pk=template_id)
    questions = Question.objects.filter(is_active=True)
    tqs = template.template_questions.select_related('question').all()
    return render(request, 'surveys/template_edit.html', {
        'template': template,
        'questions': questions,
        'tqs': tqs,
    })


@login_required
@require_POST
def template_add_question(request: HttpRequest, template_id: int) -> HttpResponse:
    template = get_object_or_404(SurveyTemplate, pk=template_id)
    question_id = int(request.POST.get('question_id'))
    question = get_object_or_404(Question, pk=question_id)
    max_order = template.template_questions.aggregate(m=Count('id'))['m'] or 0
    SurveyTemplateQuestion.objects.get_or_create(template=template, question=question, defaults={'order_index': max_order})
    return redirect('surveys:template_edit', template_id=template.id)


@login_required
@require_POST
def template_remove_question(request: HttpRequest, template_id: int, tq_id: int) -> HttpResponse:
    template = get_object_or_404(SurveyTemplate, pk=template_id)
    tq = get_object_or_404(SurveyTemplateQuestion, pk=tq_id, template=template)
    tq.delete()
    return redirect('surveys:template_edit', template_id=template.id)


@login_required
@require_POST
def template_issue(request: HttpRequest, template_id: int) -> HttpResponse:
    template = get_object_or_404(SurveyTemplate, pk=template_id)
    instance = SurveyInstance.objects.create(template=template, issued_by=request.user)
    return render(request, 'surveys/template_issue_result.html', {'instance': instance})


@login_required
def template_swap_question(request: HttpRequest, template_id: int, tq_id: int) -> HttpResponse:
    template = get_object_or_404(SurveyTemplate, pk=template_id)
    tq = get_object_or_404(SurveyTemplateQuestion, pk=tq_id, template=template)
    # choose another question with same type and similar difficulty, not already in template
    current_q = tq.question
    existing_ids = set(template.template_questions.values_list('question_id', flat=True))
    pool = Question.objects.filter(is_active=True, question_type=current_q.question_type)
    # Try same difficulty first then any
    candidates = list(pool.filter(difficulty=current_q.difficulty).exclude(id__in=existing_ids))
    if not candidates:
        candidates = list(pool.exclude(id__in=existing_ids))
    if candidates:
        tq.question = random.choice(candidates)
        tq.save(update_fields=['question'])
    return redirect('surveys:template_edit', template_id=template.id)


@login_required
def template_random_fill(request: HttpRequest, template_id: int) -> HttpResponse:
    template = get_object_or_404(SurveyTemplate, pk=template_id)
    count = int(request.GET.get('count', 10))
    difficulty = request.GET.get('difficulty')
    pool = Question.objects.filter(is_active=True)
    if difficulty:
        try:
            pool = pool.filter(difficulty=int(difficulty))
        except ValueError:
            pass
    selected = random.sample(list(pool), min(count, pool.count()))
    # clear and add
    template.template_questions.all().delete()
    for idx, q in enumerate(selected):
        SurveyTemplateQuestion.objects.create(template=template, question=q, order_index=idx)
    return redirect('surveys:template_edit', template_id=template.id)


def take_survey(request: HttpRequest, token: str) -> HttpResponse:
    survey = get_object_or_404(SurveyInstance, token=token)
    template = survey.template
    tqs = template.template_questions.select_related('question').all()
    response, _ = Response.objects.get_or_create(survey=survey, respondent=request.user if request.user.is_authenticated else None)
    if request.method == 'POST':
        # save answers
        for tq in tqs:
            q = tq.question
            key = f'q_{q.id}'
            if q.is_objective:
                val = request.POST.get(key)
                if val is not None and val != '':
                    Answer.objects.update_or_create(response=response, question=q, defaults={'numeric_score': int(val)})
            else:
                txt = request.POST.get(key, '').strip()
                img = request.FILES.get(f'{key}_img')
                Answer.objects.update_or_create(response=response, question=q, defaults={'text_answer': txt, 'image': img})
        if 'submit' in request.POST:
            response.mark_submitted()
            return redirect('surveys:survey_done', token=str(survey.token))
    return render(request, 'surveys/take_survey.html', {'survey': survey, 'tqs': tqs, 'response': response})


def survey_done(request: HttpRequest, token: str) -> HttpResponse:
    survey = get_object_or_404(SurveyInstance, token=token)
    return render(request, 'surveys/survey_done.html', {'survey': survey})


@login_required
def my_history(request: HttpRequest) -> HttpResponse:
    responses = Response.objects.filter(respondent=request.user).select_related('survey__template').order_by('-submitted_at', '-started_at')
    return render(request, 'surveys/my_history.html', {'responses': responses})


@login_required
def analytics_question_distribution(request: HttpRequest, question_id: int) -> HttpResponse:
    question = get_object_or_404(Question, pk=question_id)
    # 0-9 histogram
    buckets = {i: 0 for i in range(10)}
    for score in Answer.objects.filter(question=question, numeric_score__isnull=False).values_list('numeric_score', flat=True):
        if 0 <= score <= 9:
            buckets[score] += 1
    avg = Answer.objects.filter(question=question, numeric_score__isnull=False).aggregate(a=Avg('numeric_score'))['a']
    return render(request, 'surveys/analytics_distribution.html', {'question': question, 'buckets': buckets, 'avg': avg})


@login_required
def analytics_time_series(request: HttpRequest) -> HttpResponse:
    # Example: /analytics/series/?q=1,2,3
    ids_param = request.GET.get('q', '')
    try:
        qids = [int(x) for x in ids_param.split(',') if x.strip()]
    except ValueError:
        qids = []
    qs = Answer.objects.filter(numeric_score__isnull=False, question_id__in=qids, response__submitted_at__isnull=False)
    data = (
        qs.annotate(day=TruncDate('response__submitted_at'))
        .values('question_id', 'day')
        .annotate(avg=Avg('numeric_score'))
        .order_by('day')
    )
    # Build series dict {question_id: [{day, avg}, ...]}
    series = {}
    for row in data:
        series.setdefault(row['question_id'], []).append({'day': row['day'].isoformat(), 'avg': row['avg']})
    questions = {q.id: q for q in Question.objects.filter(id__in=qids)}
    return render(request, 'surveys/analytics_time_series.html', {'series': series, 'questions': questions})

# Create your views here.
