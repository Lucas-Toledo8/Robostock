# usuarios/tecnicos.py
from django.db.models import Q
from reserva.models import PedidoReserva  

def buscar_filtrar_bancada_tecnico(request):
    keyword = request.GET.get('search_bancada', '').strip()  
    status_filtro = request.GET.get('status_filtro_tecnico')
    
    # Define o estado padrão inicial: focado no que acabou de chegar para ser analisado!
    if status_filtro is None:
        status_filtro = 'DEVOLVIDO'
    else:
        status_filtro = status_filtro.strip()

    # Base de dados focada estritamente em Pedidos Reais
    pedidos_base = PedidoReserva.objects.all().select_related('usuario', 'user_atendente')

    # 2. Busca por palavra-chave (Matrícula, Código do Pedido ou Nome do Aluno)
    if keyword:
        pedidos_base = pedidos_base.filter(
            Q(codigo_pedido__icontains=keyword) |
            Q(nome_completo__icontains=keyword) |
            Q(matricula__icontains=keyword)
        )

    # Ordenação cronológica: os mais recentes primeiro
    pedidos_base = pedidos_base.order_by('-id')

    # Determina se uma busca focada por palavra-chave está ativa
    busca_ativa = bool(keyword)

    # 3. Separação dos QuerySets respeitando o filtro selecionado
    if status_filtro == 'ALL':
        pedidos_devolucoes = pedidos_base.filter(status_pedido='DEVOLVIDO')
        pedidos_analise = pedidos_base.filter(status_pedido='EM_ANALISE')
        pedidos_retirados = pedidos_base.filter(status_pedido='RETIRADO')
        pedidos_concluidos = pedidos_base.filter(status_pedido='CONCLUIDO')

        # Só limita a 15 registros se não houver busca ativa por palavra-chave
        if not keyword:
            pedidos_devolucoes = pedidos_devolucoes[:15]
            pedidos_analise = pedidos_analise[:15]
            pedidos_retirados = pedidos_retirados[:15]
            pedidos_concluidos = pedidos_concluidos[:15]
            
        total_geral = (pedidos_devolucoes.count() + pedidos_analise.count() + 
                       pedidos_retirados.count() + pedidos_concluidos.count())
        pedidos_para_contagem = PedidoReserva.objects.filter(id__in=[])  
        pedidos_para_contagem.count = lambda: total_geral
    else:
        # Filtra estritamente o status que o técnico escolheu, mesmo se houver keyword
        pedidos_devolucoes = pedidos_base.filter(status_pedido='DEVOLVIDO') if status_filtro == 'DEVOLVIDO' else PedidoReserva.objects.none()
        pedidos_analise = pedidos_base.filter(status_pedido='EM_ANALISE') if status_filtro == 'EM_ANALISE' else PedidoReserva.objects.none()
        pedidos_retirados = pedidos_base.filter(status_pedido='RETIRADO') if status_filtro == 'RETIRADO' else PedidoReserva.objects.none()
        pedidos_concluidos = pedidos_base.filter(status_pedido='CONCLUIDO') if status_filtro == 'CONCLUIDO' else PedidoReserva.objects.none()

        if status_filtro == 'DEVOLVIDO':
            pedidos_para_contagem = pedidos_devolucoes
        elif status_filtro == 'EM_ANALISE':
            pedidos_para_contagem = pedidos_analise
        elif status_filtro == 'RETIRADO':
            pedidos_para_contagem = pedidos_retirados
        else:
            pedidos_para_contagem = pedidos_concluidos

    return (
        pedidos_devolucoes,
        pedidos_analise,
        pedidos_retirados,
        pedidos_concluidos,
        keyword,
        status_filtro,
        busca_ativa,
        pedidos_para_contagem
    )