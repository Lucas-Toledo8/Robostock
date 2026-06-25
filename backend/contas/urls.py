# contas/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('registrar/', views.registrarUsuario, name='registrar'),
    path('login/', views.loginUsuario, name='login'),
    path('logout/', views.logoutUsuario, name='logout'),
    path('perfil/<str:slug>/', views.perfilConta, name='perfil'),
    # Novas rotas para os painéis específicos
    path('painel/atendente/', views.painel_atendente, name='painel_atendente'),
    path('painel/tecnico/', views.painel_tecnico, name='painel_tecnico'),
]