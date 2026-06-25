# reserva/context_processors.py
from .models import OrcamentoReserva, PedidoReserva
from django.db.models import Q
from datetime import timedelta
from django.utils import timezone

#=============================================================    
# FUNÇÃO CONTEXT PROCESSOR PARA ORCAMENTOS
#=============================================================    

def orcamentos_contexto(request):
    """
    Torna os dados de orçamentos, históricos e travas de monitoramento do RoboStock
    disponíveis automaticamente para qualquer template (aluno ou atendente).
    """
    if request.user.is_authenticated:
        usuario = request.user
        
        # 1. Histórico completo do aluno logado 
        todos_orcamentos = OrcamentoReserva.objects.filter(aluno=usuario).order_by('-data_reserva')
        
        # 2. Filtra especificamente os expirados para o perfil do aluno
        orcamentos_expirados = OrcamentoReserva.objects.filter(aluno=usuario, status='EXPIRADO').order_by('-data_reserva')
        
        orcamentos_em_atendimentos = OrcamentoReserva.objects.filter(aluno=usuario, status='EM_ATENDIMENTO').order_by('-data_reserva')
        
        # 3. CONTAGEM ALVO DA TRAVA: Conta apenas rascunhos e prazos acumulados
        total_acumulado_bloqueio = OrcamentoReserva.objects.filter(
            aluno=usuario, 
            status__in=['ABERTO', 'CANCELADO', 'PENDENTE', 'EXPIRADO','EM_ATENDIMENTO']
        ).count()
        
        # 4. IDENTIFICADORES DE CABEÇALHO (Flags Booleanas rápidas)
        tem_pendente_aluno = OrcamentoReserva.objects.filter(aluno=usuario, status='PENDENTE').exists()
        tem_em_atendemento_aluno = OrcamentoReserva.objects.filter(aluno=usuario, status='EM_ATENDIMENTO').exists()
        tem_expirado_aluno = orcamentos_expirados.exists()
        
        # Conta quantos registros estão como CANCELADO
        total_orcamentos_cancelados_qtd = OrcamentoReserva.objects.filter(aluno=usuario, status='CANCELADO').count()
        
        # 5. MONITORAMENTO GLOBAL PARA O ATENDENTE (Painel do Balcão)
        total_pendentes_balcao = OrcamentoReserva.objects.filter(status='PENDENTE').count()
        
        return {
            'orcamentos_aluno': todos_orcamentos,  
            'orcamentos_expirados': orcamentos_expirados,
            'orcamentos_em_atendimentos': orcamentos_em_atendimentos,
            'total_orcamentos_cancelados': total_orcamentos_cancelados_qtd,
            'total_limite_reserva': total_acumulado_bloqueio,
            'bloquear_carrinho': total_acumulado_bloqueio >= 5,
            
            'tem_em_atend': tem_em_atendemento_aluno,
            'tem_pendente': tem_pendente_aluno,
            'tem_expirado': tem_expirado_aluno,
            'alertas_pendentes_balcao': total_pendentes_balcao,
        }
        
    
    return {
        'orcamentos_aluno': [],
        'orcamentos_expirados': [],
        'orcamentos_em_atendimentos': [],
        'total_orcamentos_cancelados': 0,
        'total_limite_reserva': 0,
        'bloquear_carrinho': False,
        'tem_pendente': False,
        'tem_expirado': False,
        'tem_em_atend': False,
        'alertas_pendentes_balcao': 0,
    }
    
    
#=============================================================    
# FUNÇÃO CONTEXT PROCESSOR PARA PEDIDOS
#=============================================================    



def pedidos_contexto(request):
    """
    Gerencia estritamente os dados de Pedidos, calculando dinamicamente o prazo
    de devolução usando a estrutura real do banco de dados do RoboStock.
    """
    if request.user.is_authenticated:
        usuario_logado = request.user
        agora = timezone.now()

       
        pedidos_retirados_aluno = PedidoReserva.objects.filter(
            matricula=usuario_logado.matricula,
            status_pedido='RETIRADO'
        ).order_by('-data_retirada')[:5]

        # 2. Loop para injetar os prazos calculados na memória do Django
        for pedido in pedidos_retirados_aluno:
            if pedido.data_retirada:
                
                dias = getattr(pedido, 'dias_solicitados', 3)              
                
            else:
                pedido.data_devolucao_limite = None
                pedido.esta_atrasado = False


        # 3. Buscamos tanto os que estão DEVOLVIDO (balcão) quanto EM_ANALISE (bancada)
        pedidos_devolvidos_aluno = PedidoReserva.objects.filter(
            Q(status_pedido='DEVOLVIDO') | Q(status_pedido='EM_ANALISE'),
            matricula=usuario_logado.matricula
        ).order_by('-data_retirada')[:5]

        for pedido in pedidos_devolvidos_aluno:
            if pedido.data_retirada:
                dias = getattr(pedido, 'dias_solicitados', 3)
            else:
                pedido.data_devolucao_limite = None

        # 4. O histórico de concluídos permanece rígido: só aparece aqui quando for CONCLUIDO definitivamente
        pedidos_concluidos_aluno = PedidoReserva.objects.filter(
            matricula=usuario_logado.matricula,
            status_pedido='CONCLUIDO'
        ).order_by('-data_conclusao')[:5]
        
        for pedido in pedidos_concluidos_aluno:
            if pedido.data_conclusao:
                dias = getattr(pedido, 'dias_solicitados', 3)
            else:
                pedido.data_conclusao = None
        
        return {
            'pedidos_retirados_aluno': pedidos_retirados_aluno,
            'pedidos_devolvidos_aluno': pedidos_devolvidos_aluno,
            'pedidos_concluidos_aluno': pedidos_concluidos_aluno,
        }
        
        
    return {
        'pedidos_retirados_aluno': [],
        'pedidos_devolvidos_aluno': [],
        'pedidos_concluidos_aluno': [],
    }