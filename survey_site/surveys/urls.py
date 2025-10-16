from django.urls import path
from . import views

app_name = 'surveys'

urlpatterns = [
    path('', views.home, name='home'),
    path('bank/', views.question_bank, name='question_bank'),
    path('templates/new/', views.template_builder, name='template_builder'),
    path('templates/<int:template_id>/', views.template_edit, name='template_edit'),
    path('templates/<int:template_id>/add/', views.template_add_question, name='template_add_question'),
    path('templates/<int:template_id>/remove/<int:tq_id>/', views.template_remove_question, name='template_remove_question'),
    path('templates/<int:template_id>/random/', views.template_random_fill, name='template_random_fill'),
    path('templates/<int:template_id>/issue/', views.template_issue, name='template_issue'),
    path('templates/<int:template_id>/swap/<int:tq_id>/', views.template_swap_question, name='template_swap_question'),
    path('s/<uuid:token>/', views.take_survey, name='take_survey'),
    path('s/<uuid:token>/done/', views.survey_done, name='survey_done'),
    path('signup/', views.signup, name='signup'),
    path('signin/', views.signin, name='signin'),
    path('me/history/', views.my_history, name='my_history'),
    path('analytics/question/<int:question_id>/', views.analytics_question_distribution, name='analytics_question_distribution'),
    path('analytics/series/', views.analytics_time_series, name='analytics_time_series'),
]
