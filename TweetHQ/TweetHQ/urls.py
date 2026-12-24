from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from tweet.views import pages

urlpatterns = [
    path('admin/', admin.site.urls),
    path('tweet/', include('tweet.urls')),
    path('accounts/', include('django.contrib.auth.urls')),
    path('', pages.homepage, name='homepage'),
    path("api/v1/", include("tweet.api.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)