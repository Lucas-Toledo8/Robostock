
from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static

from . import views
from produto import views as produto_views

from core import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('contas/', include('contas.urls')),    
    path('usuarios/', include('usuarios.urls')), 
    path('carrinho/', include('carrinho.urls')),
    path('buscar/', produto_views.buscar, name='buscar'),
   
    path('reserva/', include(('reserva.urls', 'reserva'), namespace='reserva')),
    
    path('categoria/', include('categoria.urls')),
    path('produto/', include('produto.urls')),
    
    path('', views.visualizarHome, name='home'),
    path('<slug:categoria_slug>/', views.visualizarHome, name='categoria'),
    path('<slug:categoria_slug>/<slug:produto_slug>/', include('produto.urls')),
] 

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)