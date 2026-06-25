from django.urls import path
from .views import CategoriaListView, CategoriaCreateView, CategoriaUpdateView, CategoriaDeleteView

urlpatterns = [
    path('lista/', CategoriaListView.as_view(), name='categoria_lista'),
    path('novo/', CategoriaCreateView.as_view(), name='categoria_criar'),
    path('<slug:slug>/editar/', CategoriaUpdateView.as_view(), name='categoria_editar'),
    path('<slug:slug>/deletar/', CategoriaDeleteView.as_view(), name='categoria_deletar'),
]