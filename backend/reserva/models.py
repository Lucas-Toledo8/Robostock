import random
import string
import uuid
from django.db import models
from django.conf import settings
from datetime import timedelta
from django.utils import timezone
from produto.models import Produto  

# =====================================================================
# BLOCO 1: MÓDULO DE INTENÇÃO (ORÇAMENTOS / RESERVAS TEMPORÁRIAS)
# =====================================================================

class OrcamentoReserva(models.Model):
    STATUS_CHOICES = [
        ('ORÇAMENTO', 'Orçamento Criado (Aguardando Confirmação do Termo)'),
        ('ABERTO', 'Orçamento Aberto (Preenchendo/Rascunho)'),
        ('CANCELADO', 'Orçamento Abandonado/Cancelado pelo Aluno'),
        ('PENDENTE', 'Aguardando Aluno no Balcão (30 Minutos)'),
        ('EXPIRADO', 'Orçamento Expirado (Aguardando Reutilização ou Limpeza)'),
        ('EM_ATENDIMENTO', 'Em Atendimento no Balcão'),
    ]

    # O Orçamento nasce SEMPRE no site (Ex: ORC-A123FD569)
    codigo_orcamento = models.CharField(max_length=30, unique=True, editable=False)
    
    # Relacionamento com o usuário Aluno
    aluno = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='orcamentos')
    
    nome_completo_aluno = models.CharField(max_length=255)
    cpf_aluno = models.CharField(max_length=14)
    matricula_aluno = models.CharField(max_length=50)
    
    # Controle de prazos e valores
    dias_solicitados = models.PositiveIntegerField(default=1)
    preco_total = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    aceitou_termos = models.BooleanField(default=False)
    
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='ABERTO')
    
    # Registros de Datas
    data_reserva = models.DateTimeField(default=timezone.now)
    data_limite_retirada = models.DateTimeField(blank=True, null=True)

    class Meta:
        verbose_name = "Orçamento de Reserva"
        verbose_name_plural = "Orçamentos de Reserva"

    def save(self, *args, **kwargs):
        
        if not self.codigo_orcamento:
            codigo_random = ''.join(random.choices(string.ascii_uppercase + string.digits, k=9))
            self.codigo_orcamento = f"ORC-{codigo_random}"
            
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Orçamento {self.codigo_orcamento} - Status: {self.status}"


class ItemReserva(models.Model):
    # Relacionamento atualizado: Aponta para OrcamentoReserva e o campo vira 'orcamento'
    orcamento = models.ForeignKey(OrcamentoReserva, on_delete=models.CASCADE, related_name='itens')
    
    # Relacionamento com o Produto (O componente de robótica)
    produto = models.ForeignKey(Produto, on_delete=models.CASCADE)
    
    # Quantidade reservada daquele componente específico
    quantidade = models.IntegerField()
    
    # Registro histórico do preço no exato momento da reserva
    preco_no_momento = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        verbose_name = "Item do Orçamento"
        verbose_name_plural = "Itens do Orçamento"

    def sub_total(self):
        return self.quantidade * self.preco_no_momento

    def __str__(self):
        return f"{self.quantidade}x {self.produto.nome} no Orçamento {self.orcamento.codigo_orcamento}"
    
    
    
# =====================================================================
# BLOCO 2: MÓDULO FÍSICO SOBOREANO (DOCUMENTO OFICIAL DE RETIRADA)
# =====================================================================


class PedidoReserva(models.Model):
    STATUS_PEDIDO_CHOICES = [
        ('RETIRADO', 'Retirado (Produtos em posse do aluno)'),
        ('DEVOLVIDO', 'Devolvido (Devolvido pelo aluno e Aguardando análise)'),
        ('EM_ANALISE', 'Em Análise Técnica (Na Bancada)'),
        ('CONCLUIDO', 'Processo Concluído (Finalizado e Lançado)'),
    ]

    # Identificador único do pedido físico (Ex: PD-A123FD569)
    codigo_pedido = models.CharField(max_length=60, unique=True, editable=False)
    
    # =====================================================================
    # CAMPOS INDEPENDENTES: Absorvem os dados diretos do Orçamento no balcão
    # =====================================================================
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='pedidos')
    nome_completo = models.CharField(max_length=255, blank=True, null=True)
    cpf_aluno = models.CharField(max_length=14, blank=True, null=True)
    matricula = models.CharField(max_length=50, blank=True, null=True)
    
    dias_solicitados = models.PositiveIntegerField(default=1)
    preco_total = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    
    # Controle de Estados do Pedido
    status_pedido = models.CharField(max_length=50, choices=STATUS_PEDIDO_CHOICES, default='RETIRADO')
    
    # =====================================================================
    # SISTEMA QUANTITATIVO DE PONTUAÇÃO DO PEDIDO (Campos Físicos Puros)
    # =====================================================================
    pontuacao_final_pedido = models.IntegerField(
        default=0, 
        help_text="Saldo final de pontos deste pedido que afeta o score do aluno."
    )
    ponto_positivo_pedido = models.IntegerField(
        default=0,
        help_text="Pontuação positiva/bônus recebida por este pedido (Ex: +5 se tudo correto)."
    )
    penalidade_pedido_atraso = models.IntegerField(
        default=0,
        help_text="Pontuação de penalidade aplicada pelo atraso na entrega física."
    )
    penalidade_pedido_itemAusente = models.IntegerField(
        default=0,
        help_text="Pontuação severa por itens faltantes (Não mitigável por bônus)."
    )
    penalidade_pedido_itemDefeito = models.IntegerField(
        default=0,
        help_text="Pontuação de defeito baseada na escala geral (Leve, Média, Gravíssima)."
    )
    

    
    # Responsáveis pelo fluxo físico
    user_atendente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='responsavel_atendente')
    user_tecnico = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name='responsavel_tecnico')
    
    # Registros de tempo (Auditoria do Processo)
    data_retirada = models.DateTimeField(default=timezone.now)
    data_devolucao = models.DateTimeField(null=True, blank=True, help_text="Data da triagem do atendente no balcão.")
    data_analise_tecnica = models.DateTimeField(
        null=True, 
        blank=True, 
        help_text="Data e hora exata em que o técnico iniciou ou salvou a análise na bancada."
    )
    data_conclusao = models.DateTimeField(
        null=True, 
        blank=True, 
        help_text="Momento exato em que o processo mudou para CONCLUIDO e lançou tudo no estoque."
    )
    
    # Campo para armazenar a trilha de auditoria rotativa
    historico_triagem = models.JSONField(default=list, blank=True)
    
    # Observações de análise de ambos
    observacoes_atendentes = models.TextField(blank=True, null=True)
    observacoes_tecnicas = models.TextField(blank=True, null=True)

    # =====================================================================
    # VÍNCULO DE AUDITORIA E PROVA DOCUMENTAL (Auto-relacionamento)
    # =====================================================================
    pedido_original = models.ForeignKey(
        'self', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='pendencias_vinculadas',
        help_text="Prova de vínculo: aponta para o pedido original caso este registro seja uma reabertura de pendência."
    )

    # =====================================================================
    # CONTROLE DE QUITAÇÃO E RESSARCIMENTO (Caso o aluno pague ou reponha)
    # =====================================================================
    pendencia_quitada = models.BooleanField(
        default=False,
        help_text="Indica se o aluno resolveu o prejuízo de itens ausentes/defeitos pagando ou repondo."
    )
    FORMA_QUITACAO_CHOICES = [
        ('REPOSICAO_MATERIAL', 'Reposição Física (Trouxe um componente novo lacrado)'),
        ('RESSARCIMENTO_FINANCEIRO', 'Ressarcimento Financeiro (Pagou o valor do componente)'),
        ('ISENCAO_COORDENACAO', 'Isenção da Coordenação (Perdoado por despacho oficial)'),
    ]
    forma_quitacao = models.CharField(
        max_length=50,
        choices=FORMA_QUITACAO_CHOICES,
        blank=True,
        null=True,
        help_text="Forma como a pendência de itens perdidos ou destruídos foi resolvida."
    )
    comprovante_quitacao = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="Número do recibo, código da transação PIX ou identificação do novo item."
    )

    # ---------------------------------------------------------------------
    # PROPRIEDADES VISUAIS (MÁSCARAS PARA O ALUNO E PARA O DESIGN)
    # ---------------------------------------------------------------------
    @property
    def status_visao_aluno(self):
        """Se o técnico estiver trabalhando na bancada, o aluno continua vendo 'DEVOLVIDO'"""
        if self.status_pedido == 'EM_ANALISE':
            return 'DEVOLVIDO'
        return self.get_status_pedido_display()


    @property
    def possui_qualquer_penalidade(self):
        return (self.penalidade_pedido_atraso > 0 or 
                self.penalidade_pedido_itemAusente > 0 or 
                self.penalidade_pedido_itemDefeito > 0)
    
    # === DOIS MÉTODOS PedidoReserva ===

    @property
    def data_devolucao_limite(self):
        """Calcula dinamicamente a data máxima que o aluno tem para devolver"""
        if self.data_retirada:
            return self.data_retirada + timedelta(days=self.dias_solicitados)
        return None

    @property
    def esta_atrasado(self):
        """Verifica se o pedido está ou foi entregue com atraso"""
        limite = self.data_devolucao_limite
        if not limite:
            return False
            
        # Se o pedido já foi devolvido, verifica se a data de devolução passou do limite
        if self.status_pedido in ['DEVOLVIDO', 'FINALIZADO', 'CONCLUIDO'] and self.data_devolucao:
            return self.data_devolucao > limite
            
        # Se ainda está com o aluno (RETIRADO), compara com o horário atual
        return timezone.now() > limite
    
    
    
    class Meta:
        verbose_name = "Pedido de Reserva"
        verbose_name_plural = "Pedidos de Reserva"

    def __str__(self):
        return f"Pedido {self.codigo_pedido} - Status: {self.status_pedido}"


class ItemPedidoConferencia(models.Model):
    pedido = models.ForeignKey(PedidoReserva, on_delete=models.CASCADE, related_name='itens_conferidos')
    produto = models.ForeignKey(Produto, on_delete=models.PROTECT)
    preco_unitario_historico = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    
    # ---------------------------------------------------------------------
    # QUANTIDADE DO FLUXO DO PEDIDO
    # ---------------------------------------------------------------------
    quantidade_esperada = models.PositiveIntegerField(
        help_text="Quantidade total que saiu com o aluno no momento da retirada."
    )
    
    # ---------------------------------------------------------------------
    # 1ª CAMADA: TRIAGEM DO BALCÃO (ATENDENTE)
    # ---------------------------------------------------------------------
    quantidade_ausente = models.PositiveIntegerField(
        default=0,
        help_text="Quantidade que o atendente constatou que NÃO veio no kit no momento da entrega."
    )
    
  

    # ---------------------------------------------------------------------
    # 2ª CAMADA: BANCADA TÉCNICA (TÉCNICO)
    # ---------------------------------------------------------------------
    quantidade_disponivel = models.PositiveIntegerField(
        null=True, blank=True, default=None, # Mudado de default=0 para default=None
        help_text="Unidades testadas e 100% perfeitas que retornam ao estoque livre."
    )
    quantidade_defeito = models.PositiveIntegerField(
        null=True, blank=True, default=None, # Mudado de default=0 para default=None
        help_text="Unidades danificadas/queimadas por mau uso (vão para o depósito de manutenção)."
    )
    quantidade_perdida = models.PositiveIntegerField(
        null=True, blank=True, default=None, # Mudado de default=0 para default=None
        help_text="Unidades que foram confirmadas como perdidas em definitivo."
    )
    

    class Meta:
        verbose_name = "Item Conferido do Pedido"
        verbose_name_plural = "Itens Conferidos do Pedido"

    @property
    def sub_total(self):
        return self.quantidade_esperada * self.preco_unitario_historico
        
    @property
    def quantidade_recebida_balcao(self):
        """Calcula dinamicamente quantas unidades entraram fisicamente no balcão"""
        return max(0, self.quantidade_esperada - self.quantidade_ausente)

    
    @property
    def quantidade_perfeita_calculada(self):
        """
        Calcula a quantidade real que retornou perfeita para a prateleira
        evitando conflito com o campo físico do modelo.
        """
        esperada = self.quantidade_esperada if self.quantidade_esperada is not None else 0
        ausente = self.quantidade_ausente if self.quantidade_ausente is not None else 0
        defeito = self.quantidade_defeito if self.quantidade_defeito is not None else 0
        
        resultado = esperada - ausente - defeito
        return max(0, resultado)
    
    def __str__(self):
        return f"{self.produto.nome} (Esperado: {self.quantidade_esperada} | Faltou: {self.quantidade_ausente}) no Pedido {self.pedido.codigo_pedido}"
    
    
class PoliticaPenalidadeGlobal(models.Model):
    peso_atraso_por_dia = models.IntegerField(
        default=0, 
        help_text="Pontos perdidos por cada dia de atraso na entrega do kit."
    )
    peso_unidade_ausente = models.IntegerField(
        default=0, 
        help_text="Pontos perdidos por CADA UNIDADE de componente que estiver faltando."
    )
    valor_bonus_pedido = models.IntegerField(
        default=0, 
        help_text="Bônus positivo concedido ao aluno caso o pedido seja entregue 100 porcento correto."
    )

    class Meta:
        verbose_name = "Política de Penalidade Global"
        verbose_name_plural = "Políticas de Penalidade Globais"

    def __str__(self):
        return f"Configuração Ativa (Atraso: {self.peso_atraso_por_dia} pts | Ausente: {self.peso_unidade_ausente} pts)"