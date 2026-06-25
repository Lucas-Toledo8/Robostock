from django.db import models
from django.urls import reverse

# Create your models here.

class Categoria(models.Model):
    nome = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    descricao = models.TextField(max_length=255, blank=True)
    imagem = models.ImageField(upload_to='fotos/categoria/', blank=True)

    def __str__(self):
        return self.nome
    
    def get_url(self):
        return reverse('categoria', args=[self.slug])