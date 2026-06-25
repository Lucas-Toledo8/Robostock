# usuarios/admin.py
from django.contrib import admin
from .models import Aluno, Atendente, Tecnico, Professor
from contas.models import Conta

if admin.site.is_registered(Conta):
    admin.site.unregister(Conta)

class AlunoInline(admin.StackedInline):
    model = Aluno
    can_delete = False
    verbose_name_plural = 'Perfil do Aluno'
    fk_name = 'usuario'

class AtendenteInline(admin.StackedInline):
    model = Atendente
    can_delete = False
    verbose_name_plural = 'Painel do Atendente'
    fk_name = 'usuario'

class TecnicoInline(admin.StackedInline):
    model = Tecnico
    can_delete = False
    verbose_name_plural = 'Painel do Técnico'
    fk_name = 'usuario'

class ProfessorInline(admin.StackedInline):
    model = Professor
    can_delete = False
    verbose_name_plural = 'Painel do Professor'
    fk_name = 'usuario'

class ContaAdmin(admin.ModelAdmin):
    inlines = (AlunoInline, AtendenteInline, TecnicoInline, ProfessorInline)
    list_display = ('email', 'matricula', 'nomeUsuario', 'is_atendente', 'is_tecnico', 'is_professor', 'is_staff', 'is_active')
    list_filter = ('is_atendente', 'is_tecnico', 'is_professor', 'is_staff', 'is_active')
    search_fields = ('email', 'matricula', 'nomeUsuario')
    ordering = ('email',)

   
    def save_model(self, request, obj, form, change):
        
        if not change or 'password' in form.changed_data:
            obj.set_password(obj.password) 
        super().save_model(request, obj, form, change)

admin.site.register(Conta, ContaAdmin)
admin.site.register(Aluno)
admin.site.register(Atendente)
admin.site.register(Tecnico)
admin.site.register(Professor)