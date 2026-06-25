
from django.urls import path, include

from carrinho import views

urlpatterns = [
    path('', views.visualizarCarrinho, name='carrinho'),
    path('adicionar_carrinho/<int:produto_id>/', views.adicionarCarrinho, name='adicionarCarrinho'),
    path('diminuir_carrinho/<int:produto_id>/', views.diminuirQuantidadeCarrinho, name='diminuirQuantidadeCarrinho'),
    path('aumentar_carrinho/<int:produto_id>/', views.aumentarQuantidadeCarrinho, name='aumentarQuantidadeCarrinho'),
    path('remover_carrinho/<int:produto_id>/', views.removerCarrinho, name='removerCarrinho'),  
]