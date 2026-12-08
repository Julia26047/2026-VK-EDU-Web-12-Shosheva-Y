from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from questions import views as q_views
from core import views as c_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', q_views.index, name='index'),
    path('hot/', q_views.hot, name='hot'),
    path('tag/<str:tag_name>/', q_views.tag, name='tag'),
    path('question/<int:question_id>/', q_views.question, name='question'),
    path('ask/', q_views.ask, name='ask'),
    path('login/', c_views.login_view, name='login'),
    path('signup/', c_views.signup_view, name='signup'),
    path('profile/', c_views.profile_view, name='profile'),
]

if settings.DEBUG:
    import debug_toolbar
    urlpatterns = [
        path('__debug__/', include(debug_toolbar.urls)),
    ] + urlpatterns
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
