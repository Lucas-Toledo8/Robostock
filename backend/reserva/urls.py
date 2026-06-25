from django.urls import path
from . import views


app_name = 'reserva'

urlpatterns = [
    # =========================================================================
    # 1. ROTAS DO ALUNO (Fluxo de Orçamentos)
    # =========================================================================
    
 
    path('confirmar-termo/', views.realizar_checkout_reserva, name='pre_reserva_termo'),

    path('recibo/<str:codigo_orcamento>/', views.reserva_recibo, name='reserva_recibo'),

    path('painel/recibo/<str:codigo_orcamento>/', views.reserva_recibo_atendente, name='reserva_recibo_atendente'),
    
    path('recibo/<str:codigo_orcamento>/confirmar/', views.confirmar_termo_reserva, name='confirmar_pedido_final'),
    
    path('recibo/<str:codigo_orcamento>/cancelar/', views.cancelar_orcamento_aberto, name='cancelar_e_restaurar_carrinho'),
    
    path('recibo/<str:codigo_orcamento>/reativar/', views.reutilizar_orcamento_para_carrinho, name='reutilizar_orcamento_para_carrinho'),
    
    path('orcamento/<str:codigo_orcamento>/excluir/', views.limpar_um_registro, name='limpar_um_registro'),
  
    
    # =========================================================================
    # 2. ROTAS DO ATENDENTE (Efetivação e Balcão)
    # =========================================================================
    
    path('painel/pedido/<str:codigo_pedido>/', views.pedido_recibo_atendente, name='pedido_recibo_atendente'),
    
    path('pedido/<str:codigo_pedido>/triagem/', views.iniciar_triagem_devolucao, name='iniciar_triagem_devolucao'),
    
    path('pedido/<str:codigo_pedido>/processar-triagem/', views.processar_triagem_devolucao, name='processar_triagem_devolucao'),
    
    path('retirar-balcao/', views.validar_pin_e_gerar_pedido, name='validar_pin_e_gerar_pedido'),
    
    # =========================================================================
    # 3. ROTAS DO TECNICO (Analise)
    # =========================================================================
    
    path('painel/pedido-tecnico/<str:codigo_pedido>/', views.pedido_recibo_tecnico, name='pedido_recibo_tecnico'),
    
    path('pedido-tecnico/<str:codigo_pedido>/triagem/', views.iniciar_triagem_tecnica, name='iniciar_triagem_tecnica'),
   
    path('pedido/<str:codigo_pedido>/processar-triagem-tecnica/', views.processar_triagem_analise_tecnica, name='processar_triagem_analise_tecnica'),
    
    
      
]