# usuarios/atendentes.py
import os
from django.db.models import Q
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from contas.models import Conta
from reserva.models import OrcamentoReserva, PedidoReserva  


def buscar_filtrar_recibos(request):

    keyword = request.GET.get('search_recibo', '').strip()  
    status_filtro = request.GET.get('status_filtro')
    
    # Define o estado padrão inicial do painel 
    if status_filtro is None:
        status_filtro = 'PENDENTE'
    else:
        status_filtro = status_filtro.strip()

  
    orcamentos_base = OrcamentoReserva.objects.all().select_related('aluno')
    pedidos_base = PedidoReserva.objects.all().select_related('user_atendente')
    

    # 2. Aplicação de palavra-chave
    if keyword:
        orcamentos_base = orcamentos_base.filter(
            Q(codigo_orcamento__icontains=keyword) |
            Q(nome_completo_aluno__icontains=keyword) |
            Q(cpf_aluno__icontains=keyword) |
            Q(matricula_aluno__icontains=keyword)
        )
        
        pedidos_base = pedidos_base.filter(
            Q(codigo_pedido__icontains=keyword) |
            Q(nome_completo__icontains=keyword) |
            Q(matricula__icontains=keyword)
        )

    # Ordenações de prioridade cronológica
    orcamentos_base = orcamentos_base.order_by('-data_reserva')
    pedidos_base = pedidos_base.order_by('-data_retirada')

    # Determina se uma filtragem/busca focada está em andamento
    busca_ativa = bool(keyword or status_filtro != 'ALL')

    # 3. Lógica de Isolamento Dinâmico por Status e Contagem Dinâmica
    if status_filtro == 'ALL' or keyword:
        recibos_pendentes = orcamentos_base.filter(status='PENDENTE')
        recibos_em_atendimentos = orcamentos_base.filter(status='EM_ATENDIMENTO')
        recibos_expirados = orcamentos_base.filter(status='EXPIRADO')
        pedidos_retirados = pedidos_base.filter(status_pedido='RETIRADO')
        pedidos_devolucoes = pedidos_base.filter(status_pedido='DEVOLVIDO')
        pedidos_concluidos = pedidos_base.filter(status_pedido='CONCLUIDO')

        
        if not keyword:
            recibos_pendentes = recibos_pendentes[:15]
            recibos_em_atendimentos = recibos_em_atendimentos[:15]
            recibos_expirados = recibos_expirados[:15]
            pedidos_retirados = pedidos_retirados[:15]
            pedidos_devolucoes = pedidos_devolucoes[:15]
            pedidos_concluidos = pedidos_concluidos[:15]
        
        
        total_geral_encontrado = (
            recibos_pendentes.count() + 
            recibos_em_atendimentos.count() + 
            recibos_expirados.count() + 
            pedidos_retirados.count() +
            pedidos_devolucoes.count() +
            pedidos_concluidos.count()
            
        )
        
        orcamentos_para_contagem = OrcamentoReserva.objects.filter(id__in=[])  
        orcamentos_para_contagem.count = lambda: total_geral_encontrado
    else:
        # Filtragem por status único selecionado
        recibos_pendentes = orcamentos_base.filter(status='PENDENTE') if status_filtro == 'PENDENTE' else OrcamentoReserva.objects.none()
        recibos_em_atendimentos = orcamentos_base.filter(status='EM_ATENDIMENTO') if status_filtro == 'EM_ATENDIMENTO' else OrcamentoReserva.objects.none()
        recibos_expirados = orcamentos_base.filter(status='EXPIRADO') if status_filtro == 'EXPIRADO' else OrcamentoReserva.objects.none()
        
        # Puxa dinamicamente os registros da tabela definitiva baseado no select da tela
        pedidos_retirados = pedidos_base.filter(status_pedido='RETIRADO') if status_filtro == 'RETIRADO' else PedidoReserva.objects.none()
        pedidos_devolucoes = pedidos_base.filter(status_pedido='DEVOLVIDO') if status_filtro == 'DEVOLVIDO' else PedidoReserva.objects.none()
        pedidos_concluidos = pedidos_base.filter(status_pedido='CONCLUIDO') if status_filtro == 'CONCLUIDO' else PedidoReserva.objects.none()

        # O contador do cabeçalho passa a espelhar o total de registros filtrados pelo status selecionado
        if status_filtro == 'PENDENTE':
            orcamentos_para_contagem = recibos_pendentes
        elif status_filtro == 'EM_ATENDIMENTO':
            orcamentos_para_contagem = recibos_em_atendimentos
        elif status_filtro == 'EXPIRADO':
            orcamentos_para_contagem = recibos_expirados
        elif status_filtro == 'RETIRADO':
            orcamentos_para_contagem = pedidos_retirados
        elif status_filtro == 'DEVOLVIDO':
            orcamentos_para_contagem = pedidos_devolucoes
        else:
            orcamentos_para_contagem = pedidos_concluidos

    return (
        recibos_pendentes, 
        recibos_expirados, 
        recibos_em_atendimentos, 
        pedidos_retirados,
        pedidos_devolucoes,
        pedidos_concluidos,  
        keyword, 
        status_filtro, 
        busca_ativa, 
        orcamentos_para_contagem
    )
    
    
    
    