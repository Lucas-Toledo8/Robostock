from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import Conta

class ContaAdmin(UserAdmin):
    list_display = ('email', 'matricula', 'nomeUsuario', 'is_tecnico', 'is_atendente', 'is_professor', 'is_staff')
    list_filter = ('is_tecnico', 'is_atendente', 'is_professor', 'is_admin')
    ordering = ('email',)

   
    form = UserChangeForm
    add_form = UserCreationForm

  
    fieldsets = (
        (None, {'fields': ('email', 'matricula', 'nomeUsuario')}), 
        ('Cargos e Permissões', {'fields': ('is_tecnico', 'is_atendente', 'is_professor', 'is_admin', 'is_staff', 'is_active')}),
    )

   
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'matricula', 'nomeUsuario', 'password', 'is_tecnico', 'is_atendente', 'is_professor', 'is_staff', 'is_active'),
        }),
    )

    
    def save_model(self, request, obj, form, change):
        if not change:  # Se está criando o usuário agora
            obj.set_password(obj.password)
        elif 'password' in form.changed_data:  
            obj.set_password(obj.password)
        super().save_model(request, obj, form, change)


admin.site.register(Conta, ContaAdmin)