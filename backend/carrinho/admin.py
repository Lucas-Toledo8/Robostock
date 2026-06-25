from django.contrib import admin

# Register your models here.
from .models import Carrinho, CarItem

class CarrinhoAdmin(admin.ModelAdmin):
    list_display = ('car_id', 'data_criado', 'data_modificado')

class CarItemAdmin(admin.ModelAdmin):
    list_display = ('carrinho', 'produto', 'quantidade')

admin.site.register(Carrinho, CarrinhoAdmin)
admin.site.register(CarItem, CarItemAdmin)