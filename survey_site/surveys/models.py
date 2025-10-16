from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid


User = get_user_model()


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    def __str__(self) -> str:
        return self.name


class Question(models.Model):
    OBJECTIVE = 'objective'
    SUBJECTIVE = 'subjective'
    QUESTION_TYPES = [
        (OBJECTIVE, 'Objective (0-9 slider)'),
        (SUBJECTIVE, 'Subjective (text/image)')
    ]

    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='questions')
    text = models.TextField()
    question_type = models.CharField(max_length=16, choices=QUESTION_TYPES, default=OBJECTIVE)
    difficulty = models.PositiveSmallIntegerField(default=1, help_text='1-5, higher is harder')
    is_active = models.BooleanField(default=True)

    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_questions')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f"[{self.get_question_type_display()}] {self.text[:50]}"

    @property
    def is_objective(self) -> bool:
        return self.question_type == self.OBJECTIVE


class SurveyTemplate(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_survey_templates')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return self.title


class SurveyTemplateQuestion(models.Model):
    template = models.ForeignKey(SurveyTemplate, on_delete=models.CASCADE, related_name='template_questions')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    order_index = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order_index', 'id']
        unique_together = ('template', 'question')

    def __str__(self) -> str:
        return f"{self.template.title} - {self.order_index}: {self.question.text[:40]}"


class SurveyInstance(models.Model):
    template = models.ForeignKey(SurveyTemplate, on_delete=models.CASCADE, related_name='instances')
    issued_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='issued_surveys')
    issued_at = models.DateTimeField(auto_now_add=True)
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    title_override = models.CharField(max_length=200, blank=True)
    is_open = models.BooleanField(default=True)

    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_surveys')

    def __str__(self) -> str:
        return self.title

    @property
    def title(self) -> str:
        return self.title_override or self.template.title


class Response(models.Model):
    survey = models.ForeignKey(SurveyInstance, on_delete=models.CASCADE, related_name='responses')
    respondent = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='survey_responses')
    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)

    def mark_submitted(self) -> None:
        self.submitted_at = timezone.now()
        self.save(update_fields=['submitted_at'])

    def __str__(self) -> str:
        who = self.respondent.username if self.respondent else 'anonymous'
        return f"Response by {who} on {self.survey.title}"


def upload_to_answer(instance: 'Answer', filename: str) -> str:
    return f"answers/{instance.response_id}/{uuid.uuid4().hex}_{filename}"


class Answer(models.Model):
    response = models.ForeignKey(Response, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    numeric_score = models.IntegerField(null=True, blank=True)
    text_answer = models.TextField(blank=True)
    image = models.ImageField(upload_to=upload_to_answer, blank=True, null=True)

    class Meta:
        unique_together = ('response', 'question')

    def __str__(self) -> str:
        return f"Answer to Q{self.question_id} in R{self.response_id}"

    def clean(self) -> None:
        # Ensure objective questions have 0-9 numeric score; subjective ignore score
        if self.question and self.question.is_objective:
            if self.numeric_score is None:
                raise ValueError('Objective questions require a numeric score')
            if not (0 <= int(self.numeric_score) <= 9):
                raise ValueError('Score must be between 0 and 9')
        else:
            # subjective: ensure either text or image exists
            if not self.text_answer and not self.image:
                # allow empty during in-progress save
                pass

# Create your models here.
