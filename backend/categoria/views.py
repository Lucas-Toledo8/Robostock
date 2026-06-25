from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.utils.text import slugify
from django.shortcuts import redirect
from django.contrib import messages
from .models import Categoria
from .forms import CategoriaForm

class CategoriaFormMixin:
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Só injeta se não foi passado um formulário com erro
        if 'form_categoria' not in context:
            context['form_categoria'] = CategoriaForm()
        context['categorias'] = Categoria.objects.all()
        return context

class CategoriaListView(LoginRequiredMixin, CategoriaFormMixin, ListView):
    model = Categoria
    template_name = 'tecnico/cadastraProduto.html'
    context_object_name = 'categorias'

# Criar
class CategoriaCreateView(LoginRequiredMixin, CategoriaFormMixin, CreateView): 
    model = Categoria
    form_class = CategoriaForm
    template_name = 'tecnico/cadastraProduto.html'
    success_url = reverse_lazy('gestao_estoque')
    
    
    def form_valid(self, form):
        categoria = form.save(commit=False)
        categoria.slug = slugify(categoria.nome)
        if not categoria.imagem:
            categoria.imagem = 'fotos/default_img/categoria_default.png'
        categoria.save()
        messages.success(self.request, 'Categoria cadastrada com sucesso!')
        return super().form_valid(form)


# Editar
class CategoriaUpdateView(LoginRequiredMixin, UpdateView):
    model = Categoria
    form_class = CategoriaForm
    template_name = 'tecnico/cadastraProduto.html'
    slug_field = 'slug' 
    slug_url_kwarg = 'slug' 
    success_url = reverse_lazy('gestao_estoque')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_categoria'] = context['form'] 
        return context
    
    def form_valid(self, form):
        # Captura a instância do formulário antes de salvar
        categoria = form.save(commit=False)
        
        # Gera o novo slug baseado no nome atualizado
        categoria.slug = slugify(categoria.nome)
        
        # Salva o objeto no banco
        categoria.save()
        
        messages.success(self.request, 'Categoria atualizada com sucesso!')
        return redirect('gestao_estoque') # Ou o seu success_url
    
  

# Deletar
class CategoriaDeleteView(DeleteView):
    model = Categoria
    success_url = reverse_lazy('gestao_estoque')
    slug_field = 'slug'
    slug_url_kwarg = 'slug'

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Categoria excluída com sucesso!')
        return super().delete(request, *args, **kwargs)