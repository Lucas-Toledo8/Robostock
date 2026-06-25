# usuarios/relatorio.py
import pandas as pd
from reserva.models import ItemPedidoConferencia, PedidoReserva
from django.db.models import Sum, Q


def processar_dados_relatorio():
    """
    Processa os dados detalhados para a tabela do relatório.
    """
    
    queryset = ItemPedidoConferencia.objects.select_related('pedido__usuario', 'produto').all()
    
    data = list(queryset.values(
        'pedido__usuario__nomeUsuario', 'pedido__codigo_pedido', 
        'produto__nome', 'quantidade_esperada', 
        'quantidade_defeito', 'quantidade_ausente', 
        'quantidade_perdida', 'quantidade_disponivel'
    ))
    
    df = pd.DataFrame(data)
    
    if df.empty:
        return [], {'defeito': 0, 'ausente': 0, 'perdido': 0, 'disponivel': 0}

    df.fillna(0, inplace=True)
    
    relatorio_final = df.to_dict('records')
    
    totais = {
        'defeito': int(df['quantidade_defeito'].sum()),
        'ausente': int(df['quantidade_ausente'].sum()),
        'perdido': int(df['quantidade_perdida'].sum()),
        'disponivel': int(df['quantidade_disponivel'].sum()),
    }
    
    return relatorio_final, totais

def relatorio_pedidoConcluido():
    """
    Retorna totais consolidados e estrutura para gráfico.
    """
    totais = ItemPedidoConferencia.objects.aggregate(
        total_disponivel=Sum('quantidade_disponivel'),
        total_defeito=Sum('quantidade_defeito'),
        total_perdido=Sum('quantidade_perdida')
    )

    dados = {
        'disponivel': int(totais['total_disponivel'] or 0),
        'defeito': int(totais['total_defeito'] or 0),
        'perdido': int(totais['total_perdido'] or 0)
    }

    # Estrutura para o Chart.js
    dados_grafico = {
        'labels': ['Disponível', 'Defeito', 'Perdido'],
        'data': [dados['disponivel'], dados['defeito'], dados['perdido']],
        'backgroundColors': ['#28a745', '#dc3545', '#9a6e41'] 
    }

    return dados, dados_grafico


def obter_itens_levados():
    queryset = ItemPedidoConferencia.objects.all()
    data = list(queryset.values('produto__nome', 'quantidade_esperada'))
    
    df = pd.DataFrame(data)
    
    if df.empty:
        return [], 0  

    df_agrupado = df.groupby('produto__nome')['quantidade_esperada'].sum().reset_index()
    df_agrupado.rename(columns={'quantidade_esperada': 'total_levado'}, inplace=True)
    df_agrupado = df_agrupado[df_agrupado['total_levado'] > 0]
    
    # variável da soma total 
    total_geral = int(df_agrupado['total_levado'].sum())
    
    
    return df_agrupado.to_dict('records'), total_geral



def obter_dados_filtrados(filtros):
    mapeamento = {
        'disponivel': 'quantidade_disponivel',
        'defeito': 'quantidade_defeito',
        'ausente': 'quantidade_ausente',
        'perdido': 'quantidade_perdida',
    }

    # Pega o filtro atual (ex: 'disponivel')
    filtro_ativo = filtros[0] if filtros else 'disponivel'
    campo_filtro = mapeamento.get(filtro_ativo, 'quantidade_disponivel')

    # Busca otimizada filtrando apenas o que é maior que 0
    queryset = ItemPedidoConferencia.objects.select_related(
        'pedido', 'pedido__usuario', 'produto'
    ).filter(**{f'{campo_filtro}__gt': 0})[:200]

    resultados = []
    for item in queryset:
        valor = getattr(item, campo_filtro)
        
        resultados.append({
            'usuario': item.pedido.usuario.nomeUsuario if item.pedido.usuario else 'N/A',
            'pedido': item.pedido.codigo_pedido if item.pedido else 'N/A',
            'produto': item.produto.nome if item.produto else 'N/A',
            'qtd_exibida': valor if valor is not None else 0,
            'tipo_tag': filtro_ativo
        })
        
    return resultados


def obter_estatisticas_periodo(data_inicio, data_fim):
    from reserva.models import PedidoReserva
    
    # Filtra pedidos dentro do intervalo selecionado
    pedidos = PedidoReserva.objects.filter(
        data_retirada__date__gte=data_inicio,
        data_retirada__date__lte=data_fim
    )
    
    # Dicionário de contagem simples para o período
    resumo = {'RETIRADA': 0, 'DEVOLVIDO': 0, 'EM_ANALISE': 0, 'CONCLUIDO': 0}
    
    for p in pedidos:
        status = str(p.status_pedido).strip().upper()
        if status in ['RETIRADA', 'RETIRADO', 'RETIRADOS']:
            resumo['RETIRADA'] += 1
        elif status == 'DEVOLVIDO':
            resumo['DEVOLVIDO'] += 1
        elif status == 'EM_ANALISE':
            resumo['EM_ANALISE'] += 1
        elif status == 'CONCLUIDO':
            resumo['CONCLUIDO'] += 1
            
    return resumo