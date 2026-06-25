from django.http import Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta

from produto.models import Produto
from carrinho.models import Carrinho, CarItem
from carrinho.views import _getCarId
from .models import ItemPedidoConferencia, OrcamentoReserva, ItemReserva, PedidoReserva  
from .tasks import verificar_tempo_limite_orcamento_aberto
from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction


from django.contrib.auth import authenticate
from .pedidos import registra_devolucao, registra_concluido, registra_retirada
from usuarios.models import Atendente

from .redis_notificar import notificar_mudanca_status


#===================================================
#  AREA DO ALUNO
#===================================================

# PROCESSO PARA CHECAR A REALIZACAO DO ORCAMENTO
@login_required(login_url='login')
def realizar_checkout_reserva(request):
    usuario = request.user
    
    # 1. Identificação dinâmica do perfil
    perfil_aluno = getattr(usuario, 'perfil_aluno', None)
    perfil_professor = getattr(usuario, 'perfil_professor', None)
    
    perfil = perfil_aluno or perfil_professor
    
    if not perfil:
        messages.error(request, "Você não possui um perfil válido para realizar reservas.")
        return redirect('home')

    # 2. Regras de Bloqueio (APENAS para Alunos)
    if perfil_aluno:
        if perfil_aluno.score < 0:
            messages.error(request, "Você está bloqueado devido ao seu score.")
            return redirect('perfil', usuario.nomeUsuario)
        
        # Trava de 5 orçamentos aberta apenas para alunos
        total_bloqueio = OrcamentoReserva.objects.filter(
            aluno=usuario, 
            status__in=['ABERTO', 'PENDENTE', 'CANCELADO', 'EXPIRADO', 'EM_ATENDIMENTO']
        ).count()
        
        if total_bloqueio >= 5:
            messages.error(
                request, 
                "Você atingiu o limite máximo de 5 códigos acumulados. Limpe os registros ou aguarde."
            )
            return redirect('carrinho')

    # 3. Busca do Carrinho (Comum para ambos)
    try:
        session_car_id = _getCarId(request)
        carrinho_temporario = Carrinho.objects.get(car_id=session_car_id)
        itens_do_carrinho = CarItem.objects.filter(carrinho=carrinho_temporario)
    except Carrinho.DoesNotExist:
        return redirect('carrinho')

    if not itens_do_carrinho.exists():
        messages.error(request, "Seu carrinho está vazio.")
        return redirect('carrinho')

    total_reserva = sum(item.sub_total() for item in itens_do_carrinho)
    
    # 4. Criação do Orçamento (Dinâmico para Aluno ou Professor)
    orcamento = OrcamentoReserva.objects.create(
        aluno=usuario,
        status='ABERTO',
        nome_completo_aluno=f"{perfil.first_name} {perfil.last_name}".strip(),
        cpf_aluno=getattr(perfil, 'cpf', 'Não Informado'), 
        matricula_aluno=usuario.matricula,
        dias_solicitados=1,
        preco_total=total_reserva,
        aceitou_termos=False,
        data_limite_retirada=timezone.now() + timedelta(minutes=15)
    )
    
    # 5. Criação dos Itens (Comum para ambos)
    for item in itens_do_carrinho:
        ItemReserva.objects.create(
            orcamento=orcamento, 
            produto=item.produto,
            quantidade=item.quantidade,
            preco_no_momento=item.produto.preco
        )
        
    itens_do_carrinho.delete()
    carrinho_temporario.delete()
    
    verificar_tempo_limite_orcamento_aberto.apply_async((orcamento.id,), countdown=900)
    
    return redirect('reserva:reserva_recibo', codigo_orcamento=orcamento.codigo_orcamento)

# VISUALIZAR RECIBO
@login_required(login_url='login')
def reserva_recibo(request, codigo_orcamento):
    """
    VIEW COMUM: Alunos e Professores visualizam seus próprios recibos de orçamento.
    Se o orçamento não existir (já foi retirado) ou se ocorrer qualquer erro de página,
    redireciona o usuário para o perfil com uma mensagem amigável, sem quebrar.
    """
    usuario = request.user
    
    try:
        # 1. Tenta buscar o orçamento de forma segura associado ao usuário logado
        orcamento = OrcamentoReserva.objects.get(codigo_orcamento=codigo_orcamento, aluno=usuario)
        
        # 2. Carrega os itens do orçamento
        itens = orcamento.itens.all()
        
        # 3. Renderiza a página normalmente
        return render(request, 'reserva/recibo.html', {
            'orcamento': orcamento,
            'itens': itens,
        })

    except ObjectDoesNotExist:
        # CASO 1: O orçamento sumiu porque o atendente concluiu a retirada no balcão
        messages.info(
            request, 
            "Este orçamento já foi processado no balcão e gerou um pedido definitivo! Verifique seu histórico."
        )
        return redirect('perfil', slug=usuario.nomeUsuario)

    except Exception as e:
        # CASO 2: Qualquer outra quebra inesperada (erro no template, dados nulos, etc.)
        messages.error(
            request, 
            "Houve um problema ao carregar a página do recibo. Você foi redirecionado ao seu perfil."
        )
        
        return redirect('perfil', slug=usuario.nomeUsuario)


# RECIBOS ORCAMENTOS DOS ALUNOS PARA OPERAR  
@login_required(login_url='login')
def limpar_um_registro(request, codigo_orcamento):
    """Remove um orçamento específico (seja CANCELADO ou EXPIRADO) do histórico do aluno."""
    
    orcamento = get_object_or_404(
        OrcamentoReserva, 
        codigo_orcamento=codigo_orcamento, 
        aluno=request.user, 
        status__in=['ABERTO', 'CANCELADO', 'EXPIRADO']
    )
    orcamento.delete() 
    messages.success(request, f"O registro {codigo_orcamento} foi removido do seu histórico.")
    return redirect('perfil', request.user.nomeUsuario)


@login_required(login_url='login')
def confirmar_termo_reserva(request, codigo_orcamento):
    """View que intercepta o aceite de termos do Aluno."""
    
    orcamento = get_object_or_404(OrcamentoReserva, codigo_orcamento=codigo_orcamento, aluno=request.user, status='ABERTO')
    
    if request.method == 'POST':
        dias_solicitados = request.POST.get('dias_solicitados', 1)
        
        # Sincronização de estoque real de componentes antes de confirmar
        for item_reserva in orcamento.itens.all():
            produto_estoque = item_reserva.produto
            if produto_estoque.estoque < item_reserva.quantidade:
                messages.error(request, f"Desculpe, o componente {produto_estoque.nome} ficou sem estoque suficiente.")
                orcamento.status = 'CANCELADO'
                orcamento.save()
                return redirect('perfil', request.user.nomeUsuario)
                
            produto_estoque.estoque -= item_reserva.quantidade
            produto_estoque.save()
            
        orcamento.dias_solicitados = int(dias_solicitados)
        orcamento.aceitou_termos = True
        orcamento.status = 'PENDENTE'
        
        # 30 minutos regulamentares para o aluno ir buscar no balcão
        orcamento.data_limite_retirada = timezone.now() + timedelta(minutes=30)
        orcamento.save()
        
        # LOGO APÓS O SALVAMENTO: Dispara o aviso!
        notificar_mudanca_status('PENDENTE')
        
        messages.success(request, f"Orçamento {codigo_orcamento} confirmado! Dirija-se ao balcão em até 30 minutos.")
        return redirect('reserva:reserva_recibo', codigo_orcamento=orcamento.codigo_orcamento)
        
    return redirect('reserva:reserva_recibo', codigo_orcamento=codigo_orcamento)


@login_required(login_url='login')
def reutilizar_orcamento_para_carrinho(request, codigo_orcamento):
    """
    Pega num orçamento (ex: EXPIRADO/CANCELADO), devolve os itens para o carrinho
    ativo do aluno e remove o registro para ele poder renegociar.
    """
    usuario = request.user
    orcamento = get_object_or_404(OrcamentoReserva, codigo_orcamento=codigo_orcamento, aluno=usuario)
    
    session_car_id = _getCarId(request)
    carrinho_ativo, created = Carrinho.objects.get_or_create(car_id=session_car_id)
    
    for item_reserva in orcamento.itens.all():
        car_item, item_created = CarItem.objects.get_or_create(
            carrinho=carrinho_ativo,
            produto=item_reserva.produto,
            defaults={
                'quantidade': item_reserva.quantidade,
                'preco': item_reserva.preco_no_momento
            }
        )
        if not item_created:
            car_item.quantidade += item_reserva.quantidade
            car_item.save()
            
    orcamento.delete()
    messages.success(request, "Itens do orçamento devolvidos ao carrinho para edição!")
    return redirect('carrinho')


@login_required(login_url='login')
def cancelar_orcamento_aberto(request, codigo_orcamento):
    """Pega um orçamento com status 'ABERTO', devolve todos os seus itens para o carrinho ativo e o deleta."""
    usuario = request.user
    
    orcamento = get_object_or_404(OrcamentoReserva, codigo_orcamento=codigo_orcamento, aluno=usuario, status='ABERTO')
    
    session_car_id = _getCarId(request)
    carrinho_ativo, created = Carrinho.objects.get_or_create(car_id=session_car_id)
    
    for item_reserva in orcamento.itens.all():
        car_item, item_created = CarItem.objects.get_or_create(
            carrinho=carrinho_ativo,
            produto=item_reserva.produto,
            defaults={
                'quantidade': item_reserva.quantidade,
                'preco': item_reserva.preco_no_momento
            }
        )
        
        if not item_created:
            car_item.quantidade += item_reserva.quantidade
            car_item.save()
            
    orcamento.delete()
    messages.success(request, "Orçamento cancelado com sucesso e os componentes retornaram ao carrinho.")
    return redirect('carrinho')



#===================================================
#   PEDIDO DE RESERVA
#===================================================

# FUNCAO PAINEL ATENDENTE---------------------------


# FUNCAO PROCESSO PARA RETIRADO ----

@login_required(login_url='login')
def reserva_recibo_atendente(request, codigo_orcamento):
    """
    Painel de controle exclusivo do atendente para gerenciar o Orçamento/Pedido no balcão.
    Gerencia as transições: PENDENTE -> EM_ATENDIMENTO ou CANCELADO.
    """
    if not getattr(request.user, 'is_atendente', False):
        messages.error(request, "Acesso restrito aos atendentes do balcão.")
        return redirect('painel_atendente') 

    orcamento = get_object_or_404(OrcamentoReserva, codigo_orcamento=codigo_orcamento)
    itens_orcamento = orcamento.itens.all()
    
    if request.method == 'POST':
        acao = request.POST.get('acao')
        
        # AÇÃO 1: Mudar de PENDENTE para EM_ATENDIMENTO (Início da conferência)
        if acao == 'iniciar_atendimento' and orcamento.status == 'PENDENTE':
            orcamento.status = 'EM_ATENDIMENTO'
            orcamento.save()
            notificar_mudanca_status('EM_ATENDIMENTO')
            messages.info(request, f"Atendimento do orçamento {orcamento.codigo_orcamento} iniciado.")
            return redirect('reserva:reserva_recibo_atendente', codigo_orcamento=orcamento.codigo_orcamento)
            
        # AÇÃO 2: Voltar para o Painel Geral
        elif acao == 'voltar_painel':
            return redirect('painel_atendente')
            
        # AÇÃO 3: Cancelar o Orçamento (Devolve itens ao estoque)
        elif acao == 'cancelar_balcao' and orcamento.status in ['PENDENTE', 'EM_ATENDIMENTO']:
            with transaction.atomic():
                for item in orcamento.itens.all():
                    item.produto.estoque += item.quantidade
                    item.produto.save()
                    
                orcamento.status = 'CANCELADO'
                orcamento.save()
            notificar_mudanca_status('EM_ATENDIMENTO')
            messages.success(request, f"Orçamento {orcamento.codigo_orcamento} cancelado. Itens devolvidos ao estoque.")
            return redirect('painel_atendente')

    context = {
        'orcamento': orcamento,
        'itens_orcamento': itens_orcamento,
    }
    return render(request, 'reserva/recibo_atendente.html', context)




# FUNCAO PROCESSO PARA DEVOLVIDO ---

@login_required(login_url='login')
def iniciar_triagem_devolucao(request, codigo_pedido):
    """
    TELA DE TRIAGEM (GET): Carrega a página exclusiva 'recibo_triagem.html'
    para conferência física dos materiais antes de fechar o pedido.
    Apenas Atendentes, Técnicos ou Admins têm acesso.
    """
    # Segurança: Verifica se o usuário logado é um atendente, técnico ou admin
    is_atendente = getattr(request.user, 'is_atendente', False)
    is_tecnico = getattr(request.user, 'is_tecnico', False)
    is_admin = getattr(request.user, 'is_admin', False) or getattr(request.user, 'is_staff', False)

    if not (is_atendente or is_tecnico or is_admin):
        messages.error(request, "Acesso restrito à equipe técnica do laboratório.")
        return redirect('home')

    # Busca o pedido pelo código único (Ex: PD-20260605-...)
    pedido = get_object_or_404(PedidoReserva, codigo_pedido=codigo_pedido)
    
    estados_permitidos = ['RETIRADO', 'DEVOLVIDO']
    
    # Segurança adicional: Se o pedido não estiver em um estado permitido, redireciona com aviso
    if pedido.status_pedido not in estados_permitidos:
        messages.warning(request, f"Este pedido está com o status '{pedido.status_pedido}' e não pode ser triado.")
        return redirect('painel_atendente' if is_atendente else 'home')

    
    itens_conferidos = pedido.itens_conferidos.all()

    contexto = {
        'pedido': pedido,
        'itens_conferidos': itens_conferidos,
    }
    return render(request, 'reserva/recibo_triagem.html', contexto)



@login_required(login_url='login')
def processar_triagem_devolucao(request, codigo_pedido):
    """
    BALCÃO: Processa o envio (POST) do formulário de triagem feito pelo atendente.
    Valida o PIN de segurança do atendente logado e encaminha as quantidades numéricas
    de itens ausentes para o motor de regras no pedidos.py.
    """
    if request.method == 'POST':
        # 1. Busca o pedido pelo código único enviado pela URL
        pedido = get_object_or_404(PedidoReserva, codigo_pedido=codigo_pedido)
        itens_conferidos = pedido.itens_conferidos.all()
        
     
        perfil_atendente = Atendente.objects.filter(usuario=request.user).first()
        
        pin_digitado = request.POST.get('pin_atendente')
        
        if not perfil_atendente or str(perfil_atendente.pin).strip() != str(pin_digitado).strip():
            messages.error(request, "PIN de segurança incorreto! A triagem de devolução foi rejeitada.")
            return redirect('reserva:iniciar_triagem_devolucao', codigo_pedido=pedido.codigo_pedido)
        
        # 3. CAPTURA DOS DADOS DO FORMULÁRIO (Quantidades Ausentes)
        lista_itens_balcao = []
        for item in itens_conferidos:
            try:
                qtd_faltas = int(request.POST.get(f'falta_produto_{item.produto.id}', 0))
                if qtd_faltas < 0:
                    qtd_faltas = 0
            except ValueError:
                qtd_faltas = 0 
            
            lista_itens_balcao.append({
                'produto_id': item.produto.id,
                'quantidade_ausente': qtd_faltas
            })
            
        # 4. CAPTURA AS OBSERVAÇÕES DO BALCÃO
        observacoes = request.POST.get('observacoes_gerais', '').strip()

        try:
            # 5. EXECUTA O PROCEDIMENTO LÓGICO NO PEDIDOS.PY
            resultado = registra_devolucao(
                pedido_id=pedido.id, 
                lista_itens_balcao=lista_itens_balcao, 
                usuario_atendente=request.user, 
                observacoes_balcao=observacoes
            )
            
            if resultado["status"] == "SUCESSO":
                from django.utils import timezone
                
                # --- LÓGICA DA TRILHA DE AUDITORIA ROTATIVA ---
                agora_str = timezone.now().strftime('%d/%m/%Y às %H:%M')
                
                # 1. Identifica o nome do atendente logado para registro
                if hasattr(request.user, 'perfil_atendente') and request.user.perfil_atendente:
                    atendente_nome = request.user.perfil_atendente.nome_completo
                else:
                    atendente_nome = request.user.username
                
                historico = list(pedido.historico_triagem) if pedido.historico_triagem else []
                
                # 1. CHECAGEM DE SEGURANÇA DA DATA ORIGINAL
                if pedido.status_pedido == 'DEVOLVIDO':
                    acao = "Alteração de quantidades/itens ausentes"
                    nova_data_devolucao = pedido.data_devolucao 
                else:
                    acao = "Origem - Primeira Devolução no Balcão"
                    nova_data_devolucao = timezone.now()
                
                novo_registro = {
                    "atendente": atendente_nome,
                    "data": agora_str,
                    "acao": acao
                }
                
                # Regra dos 3 registros da matriz
                if len(historico) < 3:
                    historico.append(novo_registro)
                else:
                    historico = [historico[0], historico[2], novo_registro]
                
                # --- ATUALIZAÇÃO DO OBJETO ---
                pedido.historico_triagem = historico
                pedido.data_devolucao = nova_data_devolucao
                pedido.status_pedido = 'DEVOLVIDO'
                
                # Persiste no banco de dados com segurança
                pedido.save(update_fields=['data_devolucao', 'status_pedido', 'historico_triagem'])
                
                # Notificação em tempo real
                try:
                    notificar_mudanca_status('DEVOLVIDO')
                    notificar_mudanca_status(pedido.codigo_pedido, 'DEVOLVIDO')
                except Exception:
                    pass 
                
                messages.success(request, f"Triagem do Pedido {pedido.codigo_pedido} atualizada com sucesso!")
                return redirect('reserva:pedido_recibo_atendente', codigo_pedido=pedido.codigo_pedido)
          
                           
        except Exception as e:
            messages.error(request, f"Erro interno ao processar a devolução no banco de dados: {str(e)}")
            return redirect('reserva:iniciar_triagem_devolucao', codigo_pedido=pedido.codigo_pedido)
        

    return redirect('painel_atendente')



# VALIDACAO DE CONFIRMACAO PIN

@login_required(login_url='login')
def validar_pin_e_gerar_pedido(request):
    """
    Captura o PIN de segurança enviado pelo modal e processa a efetivação física da retirada.
    Consulta diretamente o modelo Atendente do app correspondente para validar o PIN.
    """
    if request.method == 'POST':
        codigo_orcamento = request.POST.get('codigo_orcamento')
        orcamento = get_object_or_404(OrcamentoReserva, codigo_orcamento=codigo_orcamento)
        pin_digitado = request.POST.get('pin_seguranca')
        
        # 1. Validação de segurança de nível de usuário
        if not getattr(request.user, 'is_atendente', False):
            messages.error(request, "Acesso negado. Usuário logado não possui permissão de atendente.")
            return redirect('reserva:reserva_recibo_atendente', codigo_orcamento=orcamento.codigo_orcamento)

        
        
        # Buscamos o registro do atendente onde a coluna 'usuario' é o request.user logado
        perfil_atendente = Atendente.objects.filter(usuario=request.user).first()
        
        # Se não encontrar o perfil na tabela de Atendentes
        if not perfil_atendente:
            messages.error(request, "Perfil de atendente não encontrado para o usuário logado no sistema.")
            return redirect('reserva:reserva_recibo_atendente', codigo_orcamento=orcamento.codigo_orcamento)
        
        # 3. CONFERÊNCIA DO PIN 
        pin_do_banco = str(perfil_atendente.pin).strip()
        pin_enviado = str(pin_digitado).strip()
        
        if pin_do_banco != pin_enviado:
            messages.error(request, "PIN de segurança incorreto! Confirmação rejeitada.")
            return redirect('reserva:reserva_recibo_atendente', codigo_orcamento=orcamento.codigo_orcamento)
        
        # 4. Segurança do Status: Só avança se a conferência no balcão foi iniciada
        if orcamento.status == 'EM_ATENDIMENTO':
            try:
                
                with transaction.atomic():
                    
                    pedido_gerado = registra_retirada(orcamento.id, request.user)
                
               
                notificar_mudanca_status('EM_ATENDIMENTO')
                messages.success(request, f"Pedido {pedido_gerado.codigo_pedido} registrado e gerado com sucesso! Materiais liberados.")
                
                
                return redirect('reserva:pedido_recibo_atendente', codigo_pedido=pedido_gerado.codigo_pedido)
                
            except Exception as e:
                # Se der erro nos modelos, estoque ou checklist, o Django desfaz tudo e NÃO deleta o orçamento
                messages.error(request, f"Erro ao processar o registro da retirada no banco de dados: {str(e)}")
                return redirect('reserva:reserva_recibo_atendente', codigo_orcamento=orcamento.codigo_orcamento)
        else:
            messages.error(request, f"Este recibo está com status '{orcamento.status}'. É obrigatório iniciar o atendimento antes de registrar a retirada.")
            return redirect('reserva:reserva_recibo_atendente', codigo_orcamento=orcamento.codigo_orcamento)
            
    return redirect('painel_atendente')



# VISUALIZAR RECIBO
@login_required(login_url='login')
def pedido_recibo_atendente(request, codigo_pedido):
    """
    HISTÓRICO DE PEDIDOS: Exibe os dados de um Pedido já retirado.
    Permite o acesso de atendentes, equipa de gestão e do próprio aluno dono do kit.
    """
    # 1. Busca focada na tabela de PedidoReserva pelo código único
    pedido = get_object_or_404(PedidoReserva, codigo_pedido=codigo_pedido)

    # 2. CAPTURA DE PERMISSÕES REAIS (Baseado no teu Model Conta)
    is_atendente = getattr(request.user, 'is_atendente', False)
    is_admin = getattr(request.user, 'is_admin', False) or getattr(request.user, 'is_staff', False)
    
    # REGRA DO ROBOSTOCK: Se não for da equipa do balcão/lab, o utilizador é um Aluno.
    is_dono_do_pedido = False
    if hasattr(request.user, 'matricula') and pedido.matricula:
        is_dono_do_pedido = (pedido.matricula == request.user.matricula)

    # 3. VALIDAÇÃO DE SEGURANÇA
    if not (is_atendente or is_admin or is_dono_do_pedido):
        messages.error(request, "Você não tem permissão para visualizar este recibo de terceiros.")
        return redirect('home')

    # 4. Se passou em alguma das condições, carrega os itens
    itens_conferidos = pedido.itens_conferidos.all()
    
   
    if pedido.matricula != request.user.matricula and not request.user.is_atendente and not request.user.is_professor:
        messages.error(request, "Você não tem permissão para acessar este recibo.")
        return redirect('perfil', request.user.nomeUsuario)

    # CÁLCULO DOS TOTAIS CONSOLIDADOS DIRETO NA VIEW
    total_disponivel = 0
    total_defeito = 0
    total_perdido = 0

    if pedido.status_pedido == 'CONCLUIDO':
        # Faz as somas do laudo técnico que o aluno precisa ver no elif
        total_disponivel = sum(item.quantidade_disponivel or 0 for item in pedido.itens_conferidos.all())
        total_defeito = sum(item.quantidade_defeito or 0 for item in pedido.itens_conferidos.all())
        total_perdido = sum(item.quantidade_ausente or 0 for item in pedido.itens_conferidos.all())
   
    # =========================================================================
    #  CÁLCULO SEGURO DO PRAZO DE DEVOLUÇÃO E DIAS DE ATRASO (VIVO)
    # =========================================================================
    data_limite = None
    dias_atraso = 0
    esta_atrasado = False  

    if pedido.data_retirada:
        try:
            dias_solicitados = int(pedido.dias_solicitados)
            # 1. Calcula a data limite teórica de entrega
            data_limite = pedido.data_retirada + timedelta(days=dias_solicitados)
            
            # 2. SE JÁ FOI DEVOLVIDO: Calcula o atraso estático baseado na data real de entrega
            if pedido.status_pedido != 'RETIRADO' and pedido.data_devolucao:
                if pedido.data_devolucao > data_limite:
                    diferenca = pedido.data_devolucao - data_limite
                    dias_atraso = diferenca.days
                    
                    # Se sobrou horas/minutos que passaram do dia, conta como +1 dia de atraso
                    if diferenca.seconds > 0:
                        dias_atraso += 1
                    esta_atrasado = True

            # 3. SE AINDA ESTÁ EM POSSE DO ALUNO ('RETIRADO'): Calculamos o atraso dinâmico em tempo real
            elif pedido.status_pedido == 'RETIRADO':
                agora = timezone.now()
                if agora > data_limite:
                    diferenca = agora - data_limite
                    dias_atraso = diferenca.days
                    
                    # Se passou um minuto sequer do horário limite, já cobra +1 dia
                    if diferenca.seconds > 0:
                        dias_atraso += 1
                    esta_atrasado = True
                        
        except (ValueError, TypeError):
            data_limite = None
            dias_atraso = 0
            esta_atrasado = False
                
            
    # =========================================================================
    #  NOVO: SOMA DO TOTAL DE ITENS AUSENTES NO BALCÃO
    # =========================================================================
    total_ausentes = 0
    for item in itens_conferidos:
        if item.quantidade_ausente:
            total_ausentes += int(item.quantidade_ausente)

    context = {
        'pedido': pedido,
        'itens_conferidos': itens_conferidos,
        'data_limite': data_limite,
        'esta_atrasado': esta_atrasado,   
        'total_ausentes': total_ausentes,
        'dias_atraso': dias_atraso,
        'total_disponivel': total_disponivel,
        'total_defeito': total_defeito,
        'total_perdido': total_perdido,
    }
    return render(request, 'reserva/recibo_pedido.html', context)





#==========================================================
# AREA TECNICA
#==========================================================


# VISUALIZAR RECIBO
@login_required(login_url='login')
def pedido_recibo_tecnico(request, codigo_pedido):
    """
    BANCADA TÉCNICA: Exibe os dados de um pedido devolvido para análise do técnico.
    Acesso restrito a técnicos e administradores.
    """
    # 1. Busca focada na tabela de PedidoReserva pelo código único
    pedido = get_object_or_404(PedidoReserva, codigo_pedido=codigo_pedido)

    # CÁLCULO DOS TOTAIS CONSOLIDADOS DIRETO NA VIEW
    total_disponivel = sum(item.quantidade_disponivel or 0 for item in pedido.itens_conferidos.all())
    total_defeito = sum(item.quantidade_defeito or 0 for item in pedido.itens_conferidos.all())
    total_perdido = sum(item.quantidade_perdida or 0 for item in pedido.itens_conferidos.all())

    # 2. Validação estrita de segurança para o perfil técnico
    is_tecnico = getattr(request.user, 'is_tecnico', False)
    is_admin = getattr(request.user, 'is_admin', False) or getattr(request.user, 'is_staff', False)

    if not (is_tecnico or is_admin):
        messages.error(request, "Acesso restrito aos técnicos do laboratório.")
        return redirect('home')


    
    # =========================================================================
    # EXCLUSIVAMENTE ISTO: SE O TÉCNICO CLICOU NO BOTÃO INICIAR
    # =========================================================================
    if request.method == 'POST' and 'iniciar_analise_tecnica' in request.POST:
        if pedido.status_pedido == 'DEVOLVIDO':
            try:
                with transaction.atomic():
                    pedido.status_pedido = 'EM_ANALISE'
                    pedido.user_tecnico = request.user  
                    pedido.save()
                
                messages.success(request, f"Status do pedido atualizado para: EM ANÁLISE")
                
                return redirect('reserva:pedido_recibo_tecnico', codigo_pedido=pedido.codigo_pedido)
            except Exception as e:
                messages.error(request, f"Erro ao atualizar status: {str(e)}")

    # 3. Carrega os itens conferidos na devolução
    itens_conferidos = pedido.itens_conferidos.all()
    
    # 4. Soma do total de itens ausentes
    total_ausentes = sum(int(item.quantidade_ausente or 0) for item in itens_conferidos)

    # 5. Cálculo do prazo e atrasos
    data_limite = None
    dias_atraso = 0
    esta_atrasado = False

    if pedido.data_retirada:
        try:
            dias_solicitados = int(pedido.dias_solicitados)
            data_limite = pedido.data_retirada + timedelta(days=dias_solicitados)
            
            if pedido.status_pedido != 'RETIRADO' and pedido.data_devolucao:
                if pedido.data_devolucao > data_limite:
                    diferenca = pedido.data_devolucao - data_limite
                    dias_atraso = diferenca.days
                    if diferenca.seconds > 0:
                        dias_atraso += 1
                    esta_atrasado = True
        except (ValueError, TypeError):
            pass

    context = {
        'pedido': pedido,
        'itens_conferidos': itens_conferidos,
        'data_limite': data_limite,
        'esta_atrasado': esta_atrasado,   
        'total_ausentes': total_ausentes,
        'dias_atraso': dias_atraso,
        'total_disponivel': total_disponivel,
        'total_defeito': total_defeito,
        'total_perdido': total_perdido,
    }
    
    return render(request, 'reserva/recibo_tecnico.html', context)




@login_required(login_url='login')
def iniciar_triagem_tecnica(request, codigo_pedido):
    """
    Muda o status do pedido de 'DEVOLVIDO' para 'EM_ANALISE'
    e redireciona o técnico para a página de triagem física dos itens.
    """
    pedido = get_object_or_404(PedidoReserva, codigo_pedido=codigo_pedido)

    # 1. Trava de segurança para garantir perfil técnico ou administrador
    is_tecnico = getattr(request.user, 'is_tecnico', False)
    is_admin = getattr(request.user, 'is_admin', False) or getattr(request.user, 'is_staff', False)

    if not (is_tecnico or is_admin):
        messages.error(request, "Acesso restrito aos técnicos do laboratório.")
        return redirect('home')

    # 2. Se o pedido acabou de vir do balcão (Status: DEVOLVIDO)
    if pedido.status_pedido == 'DEVOLVIDO':
        try:
            with transaction.atomic():
                pedido.status_pedido = 'EM_ANALISE'
                pedido.user_tecnico = request.user  # Vincula o técnico logado à bancada
                pedido.data_analise_tecnica = timezone.now()
                pedido.save()
            
            messages.success(request, f"Bancada assumida! Análise técnica do pedido {pedido.codigo_pedido} iniciada.")
        except Exception as e:
            messages.error(request, f"Erro ao iniciar análise: {str(e)}")
            return redirect('reserva:pedido_recibo_tecnico', codigo_pedido=pedido.codigo_pedido)

    # 3. Se o pedido já estava 'EM_ANALISE' (ou acabou de mudar), renderiza a página de triagem
    if pedido.status_pedido == 'EM_ANALISE':
        itens_conferidos = pedido.itens_conferidos.all()
        
        # Soma de controle se você precisar exibir resumos na tela
        total_ausentes = sum(int(item.quantidade_ausente or 0) for item in itens_conferidos)

        context = {
            'pedido': pedido,
            'itens_conferidos': itens_conferidos,
            'total_ausentes': total_ausentes,
        }
        
        return render(request, 'reserva/recibo_triagem_tecnica.html', context)

    
    messages.warning(request, "Este pedido já foi finalizado ou não está em estado de análise.")
    return redirect('reserva:pedido_recibo_tecnico', codigo_pedido=pedido.codigo_pedido)


def validar_pin_tecnico(usuario_logado, pin_digitado):
    """
    Função auxiliar isolada para validar se o usuário é Técnico e se o PIN bate.
    Busca diretamente na tabela Tecnico do app usuarios.
    """
    if not getattr(usuario_logado, 'is_tecnico', False):
        return False, "Acesso negado. Usuário logado não possui permissão de técnico."

    from usuarios.models import Tecnico  
    perfil_tecnico = Tecnico.objects.filter(usuario=usuario_logado).first()
    
    if not perfil_tecnico:
        return False, "Perfil de técnico não encontrado para o usuário logado no sistema."
    
    if str(perfil_tecnico.pin).strip() != str(pin_digitado).strip():
        return False, "PIN de segurança incorreto! Confirmação rejeitada pelo sistema."
        
    return True, "Validado"


@login_required(login_url='login')
def processar_triagem_analise_tecnica(request, codigo_pedido):
    """
    VIEW PORTARIA: Captura os dados da bancada, valida se quem está operando 
    é realmente um Técnico com PIN válido e repassa o cálculo para o pedidos.py.
    """
    pedido = get_object_or_404(PedidoReserva, codigo_pedido=codigo_pedido)
    
    if request.method == 'POST':
        pin_digitado = request.POST.get('pin_seguranca_tecnico')
        pontos_defeito = request.POST.get('pontos_defeito', 0)
        
        # 1. Validação estrita do PIN do Técnico
        valido, mensagem_erro = validar_pin_tecnico(request.user, pin_digitado)
        if not valido:
            messages.error(request, mensagem_erro)
            return redirect('reserva:iniciar_triagem_tecnica', codigo_pedido=pedido.codigo_pedido)
            
        # 2. Bloqueio de segurança por Status
        if pedido.status_pedido == 'EM_ANALISE':
            try:
                with transaction.atomic():
                    registra_concluido(
                        pedido_id=pedido.id,
                        dados_defeitos=request.POST,
                        pontos_defeito_digitado=int(pontos_defeito)
                    )
                
                notificar_mudanca_status('CONCLUIDO')
                messages.success(request, f"Triagem concluída! Pedido {pedido.codigo_pedido} finalizado e atualizado.")
                return redirect('reserva:pedido_recibo_tecnico', codigo_pedido=pedido.codigo_pedido)
                
            except Exception as e:
                messages.error(request, f"Erro ao processar as alterações no banco de dados: {str(e)}")
                return redirect('reserva:iniciar_triagem_tecnica', codigo_pedido=pedido.codigo_pedido)
        else:
            messages.error(request, f"Este pedido está com o status '{pedido.status_pedido}' e não pode receber laudo técnico.")
            return redirect('reserva:pedido_recibo_tecnico', codigo_pedido=pedido.codigo_pedido)
            
    return redirect('reserva:iniciar_triagem_tecnica', codigo_pedido=pedido.codigo_pedido)




