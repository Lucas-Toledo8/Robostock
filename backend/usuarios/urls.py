from django.urls import path
from . import views

urlpatterns = [
    # Painel Aluno=========================================
    path('perfil/editar/', views.atualizar_perfil_aluno, name='editar_perfil_aluno'),
    path('perfil/foto/atualizar/<str:slug>/', views.editar_foto_generica, name='editar_foto_generica'),
    

    # Painel Atendente======================================
    path('painel-atendente/', views.painel_atendente, name='painel_atendente'),
    
    # Painel Tecnico========================================
    path('painel-tecnico/', views.painel_tecnico, name='painel_tecnico'),
    
    path('relatorio-tecnico/', views.relatorio_tecnico, name='relatorio_tecnico'),
    
    path('registrar-funcionario/', views.registrar_funcionario, name='registrar_funcionario'),

    
    # checar a versão dos recibos no Redis
    path('painel-atendente/checar-versao/', views.checar_versao_recibos, name='checar_versao_recibos'),   
]