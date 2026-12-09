from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from questions import views as q_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', q_views.index, name='index'),
    path('hot/', q_views.hot, name='hot'),
    path('tag/<str:tag_name>/', q_views.tag, name='tag'),
    path('question/<int:question_id>/', q_views.question, name='question'),
    path('ask/', q_views.ask, name='ask'),
    path('api/like/question/<int:question_id>/', q_views.like_question, name='like_question'),
    path('api/like/answer/<int:answer_id>/', q_views.like_answer, name='like_answer'),
    path('api/question/<int:question_id>/answer/<int:answer_id>/correct/', q_views.set_correct_answer, name='set_correct_answer'),
    path('', include('core.urls')),
    path('search/', q_views.search, name='search'),
    path('api/centrifugo/token/', q_views.centrifugo_token, name='centrifugo_token'),
]

if settings.DEBUG:
    import debug_toolbar
    urlpatterns = [
        path('__debug__/', include(debug_toolbar.urls)),
    ] + urlpatterns
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
