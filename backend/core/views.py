from django.shortcuts import render

from categoria.models import Categoria
from produto.models import Produto
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator


# core/views.py

def visualizarHome(request, categoria_slug=None):
    if categoria_slug != None:
        categoria = Categoria.objects.get(slug=categoria_slug)
       
        produtos = Produto.objects.filter(
            categoria=categoria, 
            status_fisico='DISPONIVEL', 
            estoque__gt=0
        ).order_by('id')
    else:
        
        produtos = Produto.objects.filter(
            status_fisico='DISPONIVEL', 
            estoque__gt=0
        ).order_by('id')

    quantidade_total = produtos.count() 
    
    paginator = Paginator(produtos, 8) 
    page = request.GET.get('page')
    produtos_paginados = paginator.get_page(page)
    
    context = {
        'produtos': produtos_paginados,
        'quantidade': quantidade_total,
    }
    return render(request, 'home.html', context)

