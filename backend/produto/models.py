import os

from django.db import models
from django.urls import reverse

from categoria.models import Categoria

# Create your models here.

def upload_path_per_produto(instance, filename):
   
    categoria_slug = instance.categoria.slug
    # Organiza dinamicamente: fotos/produtos/sensores/foto.png
    return os.path.join('fotos', 'produtos', categoria_slug, filename)

class Produto(models.Model):
    
    # Definição dos estados físicos possíveis para o produto
    STATUS_FISICO_CHOICES = [
        ('DISPONIVEL', 'Disponível para Reserva'),
        ('PERDIDO', 'Produto Perdido ou sem entrega'),
        ('DEFEITO', 'Com Defeito / Manutenção'),
    ]
    
    nome = models.CharField(max_length=80, unique=True)
    descricao = models.TextField(max_length=300, blank=True)
    preco = models.DecimalField(max_digits=12, decimal_places=2)
    estoque = models.IntegerField()
    
    
    # MODIFICAÇÃO AQUI: Mudamos de BooleanField para CharField com choices
    status_fisico = models.CharField(
        max_length=50, 
        choices=STATUS_FISICO_CHOICES, 
        default='DISPONIVEL'
    )
    
    # Novos campos para o Balanço Patrimonial da Instituição:
    quantidade_defeito = models.PositiveIntegerField(default=0, help_text="Total histórico acumulado com defeito")
    quantidade_perdido = models.PositiveIntegerField(default=0, help_text="Total histórico acumulado de perdas")
    
    #imagem = models.ImageField(upload_to='fotos/produtos', blank=True)
    imagem = models.ImageField(
        upload_to=upload_path_per_produto, 
        default='fotos/default_img/produto_default.png', 
        blank=True
    )
    
    criado_em = models.DateTimeField(auto_now_add=True)
    modificado_em = models.DateTimeField(auto_now=True)
    slug = models.SlugField(max_length=90, unique=True)
    categoria = models.ForeignKey(Categoria, on_delete=models.CASCADE)

    def get_url(self):
        return reverse('visualizarProduto', args=[self.categoria.slug, self.slug])