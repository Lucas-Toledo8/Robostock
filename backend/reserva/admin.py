# reserva/admin.py
from django.contrib import admin
from .models import OrcamentoReserva, ItemReserva, PedidoReserva, ItemPedidoConferencia, PoliticaPenalidadeGlobal

# =========================================================================
# INLINES (Tabelas de produtos acopladas dentro dos formulários)
# =========================================================================
class ItemReservaInline(admin.TabularInline):
    model = ItemReserva
    extra = 0
    fields = ('produto', 'quantidade', 'preco_no_momento')


class ItemPedidoConferenciaInline(admin.TabularInline):
    model = ItemPedidoConferencia
    extra = 0
    fields = (
        'produto', 'quantidade_esperada', 'quantidade_ausente', 
        'quantidade_disponivel', 'quantidade_defeito', 'quantidade_perdida', 
        'preco_unitario_historico'
    )


# =========================================================================
# ADMIN DE ORÇAMENTO RESERVA
# =========================================================================
@admin.register(OrcamentoReserva)
class OrcamentoReservaAdmin(admin.ModelAdmin):
    # Colunas visíveis na listagem principal
    list_display = ('codigo_orcamento', 'aluno', 'status', 'data_reserva', 'data_limite_retirada')
    list_filter = ('status', 'data_reserva')
    search_fields = ('codigo_orcamento', 'nome_completo_aluno', 'matricula_aluno')
    
    # Trava o código gerado, liberando datas e status para você alterar nos testes
    readonly_fields = ('codigo_orcamento',)
    
    fieldsets = (
        ('Identificação do Fluxo', {
            'fields': ('codigo_orcamento', 'aluno', 'status')
        }),
        ('Dados de Cópia do Aluno', {
            'fields': ('nome_completo_aluno', 'cpf_aluno', 'matricula_aluno')
        }),
        ('Controle de Prazos e Valores', {
            'fields': ('dias_solicitados', 'preco_total', 'aceitou_termos')
        }),
        ('Datas de Auditoria (Mude aqui para testar)', {
            'fields': ('data_reserva', 'data_limite_retirada')
        }),
    )
    inlines = [ItemReservaInline]


# =========================================================================
# ADMIN DE PEDIDO RESERVA
# =========================================================================
@admin.register(PedidoReserva)
class PedidoReservaAdmin(admin.ModelAdmin):
    # 'usuario' é a coluna correta aqui
    list_display = ('codigo_pedido', 'usuario', 'status_pedido', 'data_retirada', 'data_devolucao', 'pontuacao_final_pedido')
    list_filter = ('status_pedido', 'data_retirada', 'data_devolucao')
    search_fields = ('codigo_pedido', 'nome_completo', 'matricula')
    
    readonly_fields = ('codigo_pedido',)

    fieldsets = (
        ('Informações Físicas Identificadoras', {
            'fields': ('codigo_pedido', 'usuario', 'status_pedido')
        }),
        ('Dados Cadastrais do Aluno', {
            'fields': ('nome_completo', 'cpf_aluno', 'matricula')
        }),
        ('Prazos e Valores do Pedido', {
            'fields': ('dias_solicitados', 'preco_total')
        }),
        ('Datas de Controle (Mude aqui para simular o atraso)', {
            'fields': ('data_retirada', 'data_devolucao', 'data_analise_tecnica', 'data_conclusao'),
        }),
        ('Responsáveis e Notas do Laboratório', {
            'fields': ('user_atendente', 'user_tecnico', 'observacoes_atendentes', 'observacoes_tecnicas', 'historico_triagem')
        }),
        ('Motor Gamificado (Resultados dos Cálculos)', {
            'fields': ('ponto_positivo_pedido', 'penalidade_pedido_atraso', 'penalidade_pedido_itemAusente', 'penalidade_pedido_itemDefeito', 'pontuacao_final_pedido'),
        }),
        ('Quitação de Prejuízos/Pendências', {
            'fields': ('pedido_original', 'pendencia_quitada', 'forma_quitacao', 'comprovante_quitacao')
        }),
    )
    inlines = [ItemPedidoConferenciaInline]


# =========================================================================
# ADMIN DA POLÍTICA GLOBAL DE PENALIDADES
# =========================================================================
@admin.register(PoliticaPenalidadeGlobal)
class PoliticaPenalidadeGlobalAdmin(admin.ModelAdmin):
    list_display = ('id', 'peso_atraso_por_dia', 'peso_unidade_ausente', 'valor_bonus_pedido')