import uuid
import math  
from datetime import timedelta
from django.utils import timezone
from django.db import transaction
from .models import PedidoReserva, ItemPedidoConferencia, OrcamentoReserva, PoliticaPenalidadeGlobal



#=======================================================
# AREA DO ATENDENTE 
#=======================================================


def gerar_codigo_pedido_unico():
    """
    Gera o identificador no formato: PD-AAAAMMDD-UUID32_LIMPO
    """
    data_atual = timezone.now().strftime('%Y%m%d')
    uuid_unico = uuid.uuid4().hex
    return f"PD-{data_atual}-{uuid_unico}"


@transaction.atomic
def registra_retirada(orcamento_id, perfil_atendente):
    """
    1. BALCÃO: Executado quando o aluno/professor retira os produtos.
    Cria o pedido apenas com Código e Status, transfere os dados do orçamento
    EM_ATENDIMENTO e, se der tudo certo, DELETA o orçamento.
    """
    # 1. Busca o orçamento que está em atendimento no balcão
    orcamento = OrcamentoReserva.objects.get(id=orcamento_id)
    
    codigo_pd = gerar_codigo_pedido_unico()
    
    # 2. Cria o PedidoReserva inicialmente com o código e status 'RETIRADO'
    # O user_tecnico inicia como None (vazio) de propósito até a avaliação final
    pedido = PedidoReserva.objects.create(
        codigo_pedido=codigo_pd,
        status_pedido='RETIRADO',
        
        # Transferindo os dados do orçamento para os campos do pedido
        usuario=orcamento.aluno,                     
        nome_completo=orcamento.nome_completo_aluno, 
        cpf_aluno=orcamento.cpf_aluno,
        matricula=orcamento.matricula_aluno,
        dias_solicitados=orcamento.dias_solicitados,
        preco_total=orcamento.preco_total,
        
        user_atendente=perfil_atendente,            
        user_tecnico=None,                           
        data_retirada=timezone.now()     
    )
    
    # 3. Pega todos os itens/produtos deste orçamento e transfere para a conferência do pedido
    for item_reserva in orcamento.itens.all():
        ItemPedidoConferencia.objects.create(
            pedido=pedido,
            produto=item_reserva.produto,
            quantidade_esperada=item_reserva.quantidade,
            preco_unitario_historico=item_reserva.preco_no_momento,
            
            # 1ª Camada (Atendente): Começa zerada porque ainda não foi devolvido
            quantidade_ausente=0,
            
            # 2ª Camada (Técnico): Iniciam estritamente como None!
            # Isso deixa visível no sistema que o técnico ATÉ O MOMENTO NÃO ANALISOU.
            quantidade_disponivel=None,
            quantidade_defeito=None,
            quantidade_perdida=None
        )
    
    # 4. SE DEU TUDO CERTO ATÉ AQUI: Deleta o orçamento EM_ATENDIMENTO definitivamente
    orcamento.delete()
        
    return pedido



# funcao PEDIDO DEVOLVIDO ---------------------------


def obter_politica_ativa():
    """
    Busca a primeira linha de configuração de pesos no banco de dados.
    Caso o admin ainda não tenha cadastrado nada, usa valores de segurança (fallback).
    """
    politica = PoliticaPenalidadeGlobal.objects.first()
    if not politica:
        return {
            'atraso': 5,   
            'ausente': 7,  
            'bonus': 5
        }
    return {
        'atraso': politica.peso_atraso_por_dia,
        'ausente': politica.peso_unidade_ausente,
        'bonus': politica.valor_bonus_pedido
    }








@transaction.atomic
def registra_devolucao(pedido_id, lista_itens_balcao, usuario_atendente, observacoes_balcao=""):
    pedido = PedidoReserva.objects.get(id=pedido_id)
    
    # BUSCA OS PESOS DINÂMICOS DO BANCO DE DADOS!
    politica = obter_politica_ativa()
    
    pedido.user_atendente = usuario_atendente
    pedido.data_devolucao = timezone.now()
    pedido.observacoes_atendentes = observacoes_balcao

    # =========================================================================
    #  CÁLCULO DE ATRASO COM MATH.CEIL
    # =========================================================================
    data_limite = pedido.data_retirada + timezone.timedelta(days=pedido.dias_solicitados)
    
    if timezone.now() > data_limite:
        diferenca = timezone.now() - data_limite
        segundos_totais = diferenca.total_seconds()
        
        # Converte segundos para dias (86400s = 1 dia) e arredonda qualquer fração para cima
        dias_atraso = math.ceil(segundos_totais / 86400)
        
        # USA O PESO DINÂMICO DO BANCO:
        pedido.penalidade_pedido_atraso = dias_atraso * politica['atraso']
    else:
        pedido.penalidade_pedido_atraso = 0
    # =========================================================================

    # Triagem de itens ausentes (Mantido 100% igual ao seu original)
    total_penalidade_ausente = 0
    for item_conferido in pedido.itens_conferidos.all():
        dados_tela = next((x for x in lista_itens_balcao if x['produto_id'] == item_conferido.produto.id), None)
        if dados_tela:
            qtd_ausente_digitada = int(dados_tela.get('quantidade_ausente', 0))
            item_conferido.quantidade_ausente = min(qtd_ausente_digitada, item_conferido.quantidade_esperada)
            item_conferido.save()
            
            # MULTIPLICAÇÃO AUTOMÁTICA USANDO O PESO DINÂMICO DO BANCO:
            if item_conferido.quantidade_ausente > 0:
                total_penalidade_ausente += (item_conferido.quantidade_ausente * politica['ausente'])

    pedido.penalidade_pedido_itemAusente = total_penalidade_ausente
    pedido.status_pedido = 'DEVOLVIDO'
    
    # =========================================================================
    #  ATUALIZANDO O SCORE NO PERFIL DO ALUNO REAL
    # =========================================================================
    conta_aluno = pedido.usuario  # Pega a 'Conta' vinculada ao pedido
    
    # Verifica se a conta existe e se ela tem o perfil de Aluno acoplado
    if conta_aluno and hasattr(conta_aluno, 'perfil_aluno'):
        perfil_aluno = conta_aluno.perfil_aluno  # Acessa o modelo Aluno real
        
        # Soma todas as penalidades aplicadas no balcão
        pontos_perdidos = pedido.penalidade_pedido_atraso + pedido.penalidade_pedido_itemAusente
        
        # Subtrai do score do aluno (permite ficar negativo)
        perfil_aluno.score -= pontos_perdidos
        
        # Regra de negócio: Se a pontuação ficar abaixo de 0, bloqueia o aluno
        if perfil_aluno.score < 0:
            perfil_aluno.status = 'BLOQUEADO'
            
        # Salva as alterações na tabela do Aluno
        perfil_aluno.save()
    
    
    pedido.save()
    
    return {"status": "SUCESSO", "pedido_codigo": pedido.codigo_pedido}




#=======================================================
# FUNCAO DE QUITACAO 
#=======================================================

   
# No seu arquivo pedidos.py (Quando o aluno traz o item esquecido de um pedido CONCLUIDO)
@transaction.atomic
def gerar_guia_reabertura_pendencia(pedido_original_id, usuario_atendente):
    pedido_orig = PedidoReserva.objects.get(id=pedido_original_id)
    
    # 1. Criamos o novo pedido que serve como o "Termo de Pendência"
    pedido_pendencia = PedidoReserva.objects.create(
        codigo_pedido=f"{pedido_orig.codigo_pedido}-PEND", # Identificação visual
        pedido_original=pedido_orig,                       # REGISTRO DA PROVA NO BANCO!
        usuario=pedido_orig.usuario,
        nome_completo=pedido_orig.nome_completo,
        cpf_aluno=pedido_orig.cpf_aluno,
        matricula=pedido_orig.matricula,
        status_pedido='DEVOLVIDO',                          # Entra direto para triagem/bancada
        user_atendente=usuario_atendente,
        observacoes_atendentes=f"Guia de pendência aberta para recebimento de itens esquecidos do pedido {pedido_orig.codigo_pedido}."
    )
    
    # 2. Migramos os itens que estavam em falta no original para o novo como "quantidade_esperada"
    for item_orig in pedido_orig.itens_conferidos.filter(quantidade_faltante__gt=0):
        ItemPedidoConferencia.objects.create(
            pedido=pedido_pendencia,
            produto=item_orig.produto,
            preco_unitario_historico=item_orig.preco_unitario_historico,
            quantidade_esperada=item_orig.quantidade_faltante, # O que faltava agora é o esperado
            quantidade_faltante=0
        )
        
    return pedido_pendencia



# (Ação de Quitação Direta no Balcão)
@transaction.atomic
def quitar_pendencia_por_pagamento(pedido_id, forma_resolucao, codigo_comprovante, user_atendente, justificativa):
    pedido = PedidoReserva.objects.get(id=pedido_id)
    
    # 1. Registra as provas financeiras/materiais da quitação
    pedido.pendencia_quitada = True
    pedido.forma_quitacao = forma_resolucao  # ex: 'RESSARCIMENTO_FINANCEIRO'
    pedido.comprovante_quitacao = codigo_comprovante  # ex: 'PIX-TX123456789'
    
    # 2. Como ele pagou, a penalidade por item ausente ou defeito grave é ZERADA
    pedido.penalidade_pedido_itemAusente = 0
    
    # 3. Registra quem resolveu e a auditoria em texto
    pedido.user_atendente = user_atendente
    pedido.observacoes_atendentes = (
        f"{pedido.observacoes_atendentes or ''}\n\n"
        f"[PENDÊNCIA QUITADA EM {timezone.now()}] por {user_atendente.username}.\n"
        f"Motivo: {justificativa}. Comprovante: {codigo_comprovante}."
    )
    
    # 4. Roda o motor de regras: o bônus de +5 volta a operar normalmente 
    # e calcula o saldo final positivo para o aluno!
    VALOR_BONUS_POLITICA = 5
    penalidades_mitigaveis = pedido.penalidade_pedido_atraso + pedido.penalidade_pedido_itemDefeito
    saldo_parcial = VALOR_BONUS_POLITICA - penalidades_mitigaveis
    
    pedido.pontuacao_final_pedido = saldo_parcial - pedido.penalidade_pedido_itemAusente
    
    # 5. Salva permanentemente as provas no banco de dados
    pedido.save()




#=======================================================
# AREA DO TECNICO 
#=======================================================
@transaction.atomic
def registra_concluido(pedido_id, dados_defeitos, pontos_defeito_digitado):
    """
    REGRA DE NEGÓCIO PURA (Bancada Técnica):
    Varre os itens do pedido, captura tanto defeitos quanto perdas da bancada,
    salva todos os campos físicos no banco de dados, devolve os itens perfeitos 
    ao estoque livre e atualiza o score do aluno.
    """
    pedido = PedidoReserva.objects.get(id=pedido_id)
    politica = PoliticaPenalidadeGlobal.objects.first()
    
    valor_bonus = politica.valor_bonus_pedido if politica else 10
    peso_ausencia = politica.peso_unidade_ausente if politica else 3

    # 1. Percorre item por item associado à conferência deste pedido
    for item_conferido in pedido.itens_conferidos.all():
        produto = item_conferido.produto
        
        # Recupera os inputs numéricos do formulário usando o ID do ItemConferencia
        campo_defeito_name = f"defeito_{item_conferido.id}"
        campo_perdido_name = f"perdido_{item_conferido.id}"
        
        qtd_defeito = int(dados_defeitos.get(campo_defeito_name, 0) or 0)
        qtd_perdida_bancada = int(dados_defeitos.get(campo_perdido_name, 0) or 0)
        
        # Teto físico: O que sobrou após a triagem do balcão é o limite máximo para a bancada
        qtd_maxima_bancada = max(0, item_conferido.quantidade_esperada - item_conferido.quantidade_ausente)
        
        # Trava de segurança: impede que a soma de defeitos e perdas supere o que chegou fisicamente
        if (qtd_defeito + qtd_perdida_bancada) > qtd_maxima_bancada:
            qtd_defeito = min(qtd_defeito, qtd_maxima_bancada)
            qtd_perdida_bancada = max(0, qtd_maxima_bancada - qtd_defeito)
            
        # Calcula a quantidade perfeita que pode voltar ao estoque
        qtd_disponivel_perfeita = max(0, qtd_maxima_bancada - qtd_defeito - qtd_perdida_bancada)
        
        # Atualiza os campos do ItemPedidoConferencia com os valores finais
        item_conferido.quantidade_defeito = qtd_defeito
        item_conferido.quantidade_perdida = item_conferido.quantidade_ausente + qtd_perdida_bancada
        item_conferido.quantidade_disponivel = qtd_disponivel_perfeita  
        item_conferido.save()  
        
        # 3. DEVOLVE OS COMPONENTES 100% PERFEITOS PARA A PRATELEIRA
        produto.estoque += qtd_disponivel_perfeita
        
        # Atualiza os acumuladores históricos de perdas globais do laboratório
        produto.quantidade_defeito += qtd_defeito
        produto.quantidade_perdido += (item_conferido.quantidade_ausente + qtd_perdida_bancada)
        produto.save()

    # 4. Processamento de Gamificação e Notas do Aluno
    pedido.penalidade_pedido_itemDefeito = min(max(0, int(pontos_defeito_digitado)), 7)
    pedido.ponto_positivo_pedido = valor_bonus
    
    penalidades_mitigaveis = pedido.penalidade_pedido_atraso + pedido.penalidade_pedido_itemDefeito
    saldo_parcial = pedido.ponto_positivo_pedido - penalidades_mitigaveis
    
    # As unidades ausentes constatadas no balcão geram a redução direta de score
    total_unidades_ausentes = sum(item.quantidade_ausente for item in pedido.itens_conferidos.all())
    deducao_ausencia = total_unidades_ausentes * peso_ausencia
    
    pedido.pontuacao_final_pedido = max(0, saldo_parcial) - deducao_ausencia
    
    # Atualiza o perfil de score do aluno
    perfil_aluno = pedido.usuario.perfil_aluno  
    perfil_aluno.score += pedido.pontuacao_final_pedido
    perfil_aluno.save()
        
    # 5. Fechamento definitivo do ciclo de status e datas do pedido
    pedido.status_pedido = 'CONCLUIDO'
    
    # Se por alguma falha a data de análise técnica não foi preenchida na view, carimba agora
    if not pedido.data_analise_tecnica:
        pedido.data_analise_tecnica = timezone.now()
        
    pedido.data_conclusao = timezone.now()  
    pedido.save()  
    
    return pedido



