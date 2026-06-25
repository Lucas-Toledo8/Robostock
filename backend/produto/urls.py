from django.urls import path
from produto import views

urlpatterns=[
    path('', views.visualizarProduto, name='visualizarProduto'),
    
    # PAGINA CENTRALIZADO CADASTRO DE PRODUTO E CATEGORIA
    path('gestao/', views.GestaoEstoqueView.as_view(), name='gestao_estoque'),
    
    # CRUD PRODUTOS------------------------------------------------------
    path('lista/', views.ProdutoListView.as_view(), name='produto_lista'),
    path('novo/', views.ProdutoCreateView.as_view(), name='produto_criar'),
    path('editar/<slug:slug>/', views.ProdutoUpdateView.as_view(), name='produto_editar'),
    path('deletar/<slug:slug>/', views.ProdutoDeleteView.as_view(), name='produto_deletar'),
    
]