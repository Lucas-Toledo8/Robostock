from django.shortcuts import render
from django.urls import reverse_lazy


from carrinho.models import CarItem
from carrinho.views import _getCarId
import produto
from .models import Produto
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db.models import Q

from django.utils.text import slugify
from django.views.generic import TemplateView, ListView, CreateView, UpdateView, DeleteView
from django.contrib import messages

from .forms import ProdutoForm
from categoria.models import Categoria
from categoria.forms import CategoriaForm



# Create your views here.

def visualizarProduto(request, categoria_slug, produto_slug):
    try:
        produto = Produto.objects.get(categoria__slug=categoria_slug, slug=produto_slug)
        esta_carrinho = CarItem.objects.filter(carrinho__car_id = _getCarId(request), produto = produto).exists()
        item = CarItem.objects.filter(carrinho__car_id = _getCarId(request), produto = produto).first()   
    except Exception as e:        
        raise (e)
    
    contexto = {
        'produto': produto,
        'esta_carrinho': esta_carrinho,
        'item': item
    }
    
    return render(request, 'loja/product-detail.html', contexto)


def buscar(request):
    
    produtos_paginados = Produto.objects.none() 
    quantidade_total = 0
    
    if 'keyword' in request.GET:
        keyword = request.GET['keyword']
        if keyword:
            # 1. Busca todos os registros com o critério (Nome ou Descrição)
            todos_resultados = Produto.objects.order_by('-criado_em').filter(
                Q(nome__icontains=keyword) | Q(descricao__icontains=keyword)
            )
            
            # 2. Registra o contador real do banco de dados
            quantidade_total = todos_resultados.count()
            
            # 3. Configura a paginação: fatia o QuerySet em blocos de 6 itens
            paginator = Paginator(todos_resultados, 6) 
            page = request.GET.get('page') 
            produtos_paginados = paginator.get_page(page)
            
    contexto = {
        'produtos': produtos_paginados,
        'quantidade': quantidade_total, 
    }
    
    return render(request, 'loja/search-result.html', contexto)


#===========================================
#    Cadastro dos Produto
#===========================================

class GestaoEstoqueView(TemplateView):
    template_name = 'tecnico/cadastraProduto.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categorias'] = Categoria.objects.all().order_by('nome')
        context['produtos_lista'] = Produto.objects.all().order_by('nome')
        
        # Formulários separados e nomeados
        context['form_produto'] = ProdutoForm()
        context['form_categoria'] = CategoriaForm()
        return context


class ProdutoListView(ListView):
    model = Produto
    template_name = 'tecnico/cadastraProduto.html'
    context_object_name = 'produto_lista' 

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = ProdutoForm() 
        return context


# Criar
class ProdutoCreateView(CreateView):
    model = Produto
    form_class = ProdutoForm
    template_name = 'tecnico/cadastraProduto.html'
    success_url = reverse_lazy('gestao_estoque') 

    def form_valid(self, form):
        # 1. Cria a instância sem salvar
        produto = form.save(commit=False)
        
        # 2. Gera o slug
        produto.slug = slugify(produto.nome)
        
        # 3. Define o status automaticamente como DISPONIVEL
        produto.status_fisico = 'DISPONIVEL'
        
        produto.save()
        
        messages.success(self.request, 'Produto cadastrada com sucesso!')
        return super().form_valid(form)
     
    
# Editar
class ProdutoUpdateView(UpdateView):
    model = Produto
    form_class = ProdutoForm
    template_name = 'tecnico/cadastraProduto.html'
    success_url = reverse_lazy('gestao_estoque')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_produto'] = context['form']
        context['categorias'] = Categoria.objects.all()
        context['produtos_lista'] = Produto.objects.all()
        return context
    
    def form_valid(self, form):
        produto = form.save(commit=False)
        produto.slug = slugify(produto.nome) 
        produto.save()
        messages.success(self.request, 'Produto atualizado com sucesso!')
        return super().form_valid(form)

# Deletar
class ProdutoDeleteView(DeleteView):
    model = Produto
    success_url = reverse_lazy('gestao_estoque')
    slug_field = 'slug'
    slug_url_kwarg = 'slug'

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Produto excluído com sucesso!')
        return super().delete(request, *args, **kwargs)
    
    
