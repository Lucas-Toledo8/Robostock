from django import forms
from .models import Categoria

class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ['nome', 'descricao', 'imagem']
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control', 'required': 'true'}),
            'descricao': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'required': 'true'}),
            'imagem': forms.FileInput(attrs={'class': 'form-control'}),
        }