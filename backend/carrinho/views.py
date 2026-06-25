from django.contrib import messages

from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from carrinho.models import CarItem, Carrinho
from produto.models import Produto
from django.core.exceptions import ObjectDoesNotExist

# metodo para associar o carrinho a uma sessão do usuário
# a o usuario da sessao
def _getCarId(request):
    carSession = request.session.session_key
    if not carSession:
        carSession = request.session.create()
    return carSession

def adicionarCarrinho(request, produto_id):
    # buscar o produto no banco de dados
    produto = Produto.objects.get(id=produto_id)
    
    # criar o carrinho para adicionar o produto
    try:
        carrinho = Carrinho.objects.get(car_id = _getCarId(request))
    except Carrinho.DoesNotExist:
        carrinho = Carrinho.objects.create(car_id = _getCarId(request))
    carrinho.save()

    # adicionar o produto ao carrinho
    try:
        carItem = CarItem.objects.get(produto = produto, carrinho = carrinho)
        if carItem.quantidade < carItem.produto.estoque:
            carItem.quantidade += 1
            carItem.preco = produto.preco
            carItem.save()
    except CarItem.DoesNotExist:
        carItem = CarItem.objects.create(produto =produto, quantidade=1, preco=produto.preco, carrinho=carrinho)
        carItem.save()
    
    # redirecionar o usuário para a página do carrinho
    return redirect('carrinho')

# Create your views here.
@never_cache
def visualizarCarrinho(request, carItens=None, quantidade=0, total =0):
    try:
        carrinho = Carrinho.objects.get(car_id = _getCarId(request))
        carItens = CarItem.objects.filter(carrinho=carrinho).order_by('id')
        for item in carItens:
            total += (item.produto.preco * item.quantidade)
            quantidade += item.quantidade
    except ObjectDoesNotExist:
        pass
    
    contexto = {
        'carItens': carItens,
        'total': total,
        'quantidade': quantidade
    }
    
    return render(request, 'loja/carrinho.html', contexto)


def diminuirQuantidadeCarrinho(request, produto_id):
    carrinho = Carrinho.objects.get(car_id = _getCarId(request))
    produto = Produto.objects.get(id=produto_id)
    carItem = CarItem.objects.get(produto=produto, carrinho=carrinho)
    if carItem.quantidade > 1:
        carItem.quantidade -= 1
        carItem.save()
    else:
        carItem.delete()
    
    return redirect('carrinho')

def aumentarQuantidadeCarrinho(request, produto_id):
    carrinho = Carrinho.objects.get(car_id = _getCarId(request))
    produto = Produto.objects.get(id=produto_id)
    carItem = CarItem.objects.get(produto=produto, carrinho=carrinho)
    if carItem.quantidade < carItem.produto.estoque:
        carItem.quantidade += 1
        carItem.save()
    else:
        
        messages.error(request, "Desculpe, só temos {carItem.produto.estoque} unidades em estoque.")
    
    return redirect('carrinho')

def removerCarrinho(request, produto_id):
    carrinho = Carrinho.objects.get(car_id = _getCarId(request))
    produto = get_object_or_404(Produto, id=produto_id)
    carItem = CarItem.objects.get(produto=produto, carrinho=carrinho)
    carItem.delete()
    
    return redirect('carrinho')



    
