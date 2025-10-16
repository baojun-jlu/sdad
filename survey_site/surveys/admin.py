from django.contrib import admin
from .models import Category, Question, SurveyTemplate, SurveyTemplateQuestion, SurveyInstance, Response, Answer
from django.db.models import Avg, Count


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    search_fields = ['name']


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['text', 'question_type', 'category', 'difficulty', 'is_active', 'avg_score', 'answers_count']
    list_filter = ['question_type', 'category', 'is_active']
    search_fields = ['text']

    def avg_score(self, obj):
        data = Answer.objects.filter(question=obj, numeric_score__isnull=False).aggregate(avg=Avg('numeric_score'))
        return data['avg']

    def answers_count(self, obj):
        return Answer.objects.filter(question=obj).count()


class SurveyTemplateQuestionInline(admin.TabularInline):
    model = SurveyTemplateQuestion
    extra = 0


@admin.register(SurveyTemplate)
class SurveyTemplateAdmin(admin.ModelAdmin):
    inlines = [SurveyTemplateQuestionInline]
    list_display = ['title', 'created_by', 'created_at']
    search_fields = ['title']


@admin.register(SurveyInstance)
class SurveyInstanceAdmin(admin.ModelAdmin):
    list_display = ['title', 'template', 'issued_by', 'issued_at', 'is_open']
    list_filter = ['is_open']
    search_fields = ['title_override', 'template__title']


class AnswerInline(admin.TabularInline):
    model = Answer
    extra = 0


@admin.register(Response)
class ResponseAdmin(admin.ModelAdmin):
    list_display = ['survey', 'respondent', 'started_at', 'submitted_at']
    inlines = [AnswerInline]
