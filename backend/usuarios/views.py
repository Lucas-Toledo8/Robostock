# usuarios/views.py
import os
import uuid
from django.utils.text import slugify
from django.db import transaction
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from contas.models import Conta
from .models import Aluno, Atendente, Professor, Tecnico

from reserva.models import ItemPedidoConferencia, PedidoReserva

from .atendentes import buscar_filtrar_recibos 
from .tecnico import buscar_filtrar_bancada_tecnico
from .relatorio import processar_dados_relatorio, relatorio_pedidoConcluido, obter_itens_levados, obter_dados_filtrados, obter_estatisticas_periodo

# RELATORIO
from django.db.models import Sum
from django.http import JsonResponse

# Redis NOTIFICA
from reserva.redis_notificar import redis_client 



#---------------------------------------------------------------
#       PERFIL USUARIO ALUNO
#---------------------------------------------------------------


def registrarUsuarioAluno(dados):
    
    # 1. Campos obrigatórios: Verifica se todos os campos essenciais estão presentes
    campos_obrigatorios = ['first_name', 'last_name', 'email', 'matricula', 'password', 'confirm_password']
    
    for campo in campos_obrigatorios:
        if not dados.get(campo):
            return False, f"O campo {campo} é obrigatório."

    # 2. Comparação de Passwords (Segurança no Django)
    if dados['password'] != dados['confirm_password']:
        return False, "As passwords não coincidem."
    
    try:
        with transaction.atomic():
            # 1. Nova Lógica de Identidade: Apenas UUID de 16 caracteres
            slug_unico = str(uuid.uuid4()).replace('-', '')[:16]

            # 2. Criação da Conta (Credencial de Acesso)
            user = Conta.objects.create_user(
                email=dados['email'],
                matricula=dados['matricula'],
                nomeUsuario=slug_unico,
                password=dados['password']
            )

            # 3. Criação do Perfil Aluno com TODOS os campos do modelo Aluno
            Aluno.objects.create(
                usuario=user,
                first_name=dados['first_name'],
                last_name=dados['last_name'],
                telefone=dados.get('telefone'),
                sexo=dados.get('sexo'),
                cpf=dados.get('cpf'),
                data_nascimento=dados.get('data_nascimento'),
                cargo=dados.get('cargo', 'Aluno'),
                profile_picture=dados.get('profile_picture') or 'users/profile_default/default_user.png'
            )
            return True, "Usuário e Perfil criados com sucesso!"
    except Exception as e:
        return False, f"Erro no processamento: {str(e)}"


@login_required
def atualizar_perfil_aluno(request):
    if request.method == 'POST':
        aluno = request.user.perfil_aluno
        
        aluno.first_name = request.POST.get('first_name')
        aluno.last_name = request.POST.get('last_name')
        aluno.telefone = request.POST.get('telefone')
        
        aluno.save()
        messages.success(request, "Dados atualizados!")
        
        return redirect('perfil', slug=request.user.nomeUsuario)



#----------------------------------------------------------------
#       EDITAR FOTO DE USUARIOS NO GERAL
#----------------------------------------------------------------

@login_required
def editar_foto_generica(request, slug):
    if request.method == 'POST':
        conta_alvo = get_object_or_404(Conta, nomeUsuario=slug)
        
        # Busca dinamicamente qualquer um dos perfis existentes na conta
        perfil = (getattr(conta_alvo, 'perfil_aluno', None) or 
                  getattr(conta_alvo, 'perfil_atendente', None) or 
                  getattr(conta_alvo, 'perfil_tecnico', None) or 
                  getattr(conta_alvo, 'perfil_professor', None))
        
        nova_foto = request.FILES.get('profile_picture')

        if perfil and nova_foto:
            if perfil.profile_picture and 'default_user.png' not in perfil.profile_picture.path:
                caminho_foto_antiga = perfil.profile_picture.path
                if os.path.exists(caminho_foto_antiga):
                    os.remove(caminho_foto_antiga)

            perfil.profile_picture = nova_foto
            perfil.save()
            messages.success(request, "Foto atualizada!")
        return redirect(request.META.get('HTTP_REFERER', request.path_info))
       
    
    
    
#----------------------------------------------------------------
#       PERFIL USUARIO ATENDENTE
#----------------------------------------------------------------

def registrarUsuarioAtendente(dados):
    campos_obrigatorios = ['first_name', 'last_name', 'email', 'matricula', 'password', 'confirm_password', 'pin']
    
    for campo in campos_obrigatorios:
        if not dados.get(campo):
            return False, f"O campo {campo} é obrigatório."

    if dados['password'] != dados['confirm_password']:
        return False, "As passwords não coincidem."
    
    try:
        with transaction.atomic():
            # Gera o UUID de 16 caracteres idêntico ao processo do Aluno
            slug_unico = str(uuid.uuid4()).replace('-', '')[:16]

            # Cria a conta base marcando a permissão do atendente
            user = Conta.objects.create_user(
                email=dados['email'],
                matricula=dados['matricula'],
                nomeUsuario=slug_unico,
                password=dados['password']
            )
            user.is_atendente = True  
            user.save()

            # Cria o perfil do Atendente amarrado à conta
            Atendente.objects.create(
                usuario=user,
                first_name=dados['first_name'],
                last_name=dados['last_name'],
                pin=dados['pin'],
                cargo=dados.get('cargo', 'Atendente'),
                profile_picture=dados.get('profile_picture') or 'users/profile_default/default_user.png'
            )
            return True, "Atendente registrado com sucesso!"
    except Exception as e:
        return False, f"Erro no processamento: {str(e)}"
    

@login_required
def painel_atendente(request):
    if not hasattr(request.user, 'is_atendente') or not request.user.is_atendente:
        messages.error(request, "Acesso restrito a atendentes.")
        return redirect('home')

    # 1. Executa a função de filtros e buscas gerais do painel
    (
        recibos_pendentes, 
        recibos_expirados, 
        recibos_em_atendimentos, 
        pedidos_retirados,  
        pedidos_devolucoes,
        pedidos_concluidos,
        keyword, 
        status_filtro, 
        busca_ativa, 
        orcamentos_totais   
    ) = buscar_filtrar_recibos(request)



    contexto = {
        'recibos_pendentes': recibos_pendentes,
        'recibos_expirados': recibos_expirados,
        'recibos_em_atendimentos': recibos_em_atendimentos,
        'pedidos_retirados': pedidos_retirados,  
        'pedidos_devolucoes': pedidos_devolucoes,
        'pedidos_concluidos': pedidos_concluidos,  
        'resultados_busca': orcamentos_totais, 
        'keyword': keyword,
        'status_filtro': status_filtro,
        'busca_ativa': busca_ativa,
        'total_resultados': orcamentos_totais.count(),  
    }

    return render(request, 'atendente/painel_atendente.html', contexto)



#----------------------------------------------------------------
#       Checar Notificacao do REDIS
#----------------------------------------------------------------


def checar_versao_recibos(request):
    """
    Retorna a versão de cada bloco de status gravada no Redis.
    O AJAX vai receber um dicionário completo.
    """
    lista_status = ['PENDENTE', 'EM_ATENDIMENTO', 'RETIRADO', 'DEVOLVIDO', 'EXPIRADO']
    dados_versoes = {}
    
    for status in lista_status:
        valor = redis_client.get(f"versao_{status}") or "0"
        dados_versoes[status.lower()] = int(valor) 
        
   
    return JsonResponse(dados_versoes)



#----------------------------------------------------------------
#       PERFIL USUARIO PROFESSOR
#----------------------------------------------------------------
    
def registrarUsuarioProfessor(dados):
    campos_obrigatorios = ['first_name', 'last_name', 'email', 'matricula', 'password', 'confirm_password']
    for campo in campos_obrigatorios:
        if not dados.get(campo):
            return False, f"O campo {campo} é obrigatório."

    if dados['password'] != dados['confirm_password']:
        return False, "As passwords não coincidem."
    
    try:
        with transaction.atomic():
            slug_unico = str(uuid.uuid4()).replace('-', '')[:16]
            user = Conta.objects.create_user(
                email=dados['email'],
                matricula=dados['matricula'],
                nomeUsuario=slug_unico,
                password=dados['password']
            )
            user.is_professor = True  
            user.save()

            Professor.objects.create(
                usuario=user,
                first_name=dados['first_name'],
                last_name=dados['last_name'],
                cargo=dados.get('cargo', 'Professor'),
                profile_picture=dados.get('profile_picture') or 'users/profile_default/default_user.png'
            )
            return True, user
    except Exception as e:
        return False, str(e)
    
 
#----------------------------------------------------------------
#       PERFIL USUARIO TECNICA
#----------------------------------------------------------------
    
def registrarUsuarioTecnico(dados):
    campos_obrigatorios = ['first_name', 'last_name', 'email', 'matricula', 'password', 'confirm_password','pin']
    for campo in campos_obrigatorios:
        if not dados.get(campo):
            return False, f"O campo {campo} é obrigatório."

    if dados['password'] != dados['confirm_password']:
        return False, "As passwords não coincidem."
    
    try:
        with transaction.atomic():
            slug_unico = str(uuid.uuid4()).replace('-', '')[:16]
            user = Conta.objects.create_user(
                email=dados['email'],
                matricula=dados['matricula'],
                nomeUsuario=slug_unico,
                password=dados['password']
            )
            user.is_tecnico = True  
            user.save()

            Tecnico.objects.create(
                usuario=user,
                first_name=dados['first_name'],
                last_name=dados['last_name'],
                pin=dados['pin'],  
                cargo=dados.get('cargo', 'Tecnico'),
                profile_picture=dados.get('profile_picture') or 'users/profile_default/default_user.png'
            )
            return True, user
    except Exception as e:
        return False, str(e)
    


@login_required
def painel_tecnico(request):
    if not hasattr(request.user, 'is_tecnico') or not request.user.is_tecnico:
        messages.error(request, "Acesso restrito a técnicos do laboratório.")
        return redirect('home')

    # 1. Executa o filtro expandido focado na bancada de testes e relatórios
    (
        pedidos_devolucoes, 
        pedidos_analise,
        pedidos_retirados,
        pedidos_concluidos, 
        keyword, 
        status_filtro, 
        busca_ativa, 
        pedidos_totais
    ) = buscar_filtrar_bancada_tecnico(request)
    
    pedidos_todos = PedidoReserva.objects.select_related('usuario').prefetch_related('itens_conferidos__produto')
    
    relatorio_geral = []
    totais = {'defeito': 0, 'ausente': 0, 'perdido': 0, 'disponivel': 0}
    
    # 2. PERCORRER ITENS: Estrutura responsável de soma e organização
    for pedido in pedidos_todos:
        for item in pedido.itens_conferidos.all():
            # Soma global
            totais['defeito'] += (item.quantidade_defeito or 0)
            totais['ausente'] += (item.quantidade_ausente or 0)
            totais['perdido'] += (item.quantidade_perdida or 0)
            totais['disponivel'] += (item.quantidade_disponivel or 0)
            
            # Adiciona ao relatório
            relatorio_geral.append({
                'usuario': getattr(pedido.usuario, 'nomeUsuario', str(pedido.usuario)),
                'codigo_pedido': pedido.codigo_pedido,
                'status': pedido.get_status_pedido_display(),
                'produto': item.produto.nome,
                'esperado': item.quantidade_esperada,
                'defeito': item.quantidade_defeito or 0,
                'ausente': item.quantidade_ausente or 0,
                'perdido': item.quantidade_perdida or 0,
                'disponivel': item.quantidade_disponivel or 0,
            })

    relatorio_consolidado = ItemPedidoConferencia.objects.values(
        'produto__nome'
    ).annotate(
        total_esperado=Sum('quantidade_esperada'),
        total_defeito=Sum('quantidade_defeito'),
        total_ausente=Sum('quantidade_ausente'),
        total_perdido=Sum('quantidade_perdida'),
        total_disponivel=Sum('quantidade_disponivel')
    ).order_by('produto__nome')

    contexto = {
        'pedidos_devolucoes': pedidos_devolucoes,  
        'pedidos_analise': pedidos_analise,        
        'pedidos_retirados': pedidos_retirados,    
        'pedidos_concluidos': pedidos_concluidos,  
        'keyword': keyword,
        'status_filtro': status_filtro,
        'busca_ativa': busca_ativa,
        'total_resultados': pedidos_totais.count(),
        'relatorio_geral': relatorio_geral,
        'totais': totais,
        'relatorio_consolidado': relatorio_consolidado,  
    }

    return render(request, 'tecnico/painel_tecnico.html', contexto)   





@login_required
def relatorio_tecnico(request):
  
    if not getattr(request.user, 'is_tecnico', False):
        return redirect('home')

    # 1. Busca os dados processados para a tabela
    relatorio_final, totais = processar_dados_relatorio()
    
    # 2. Busca os dados agregados para os gráficos
    totais_concluidos, dados_grafico = relatorio_pedidoConcluido()
    
    # 3. total de levados 
    itens_levados, soma_total_levados = obter_itens_levados()
    
    # 4. relatorio tabela que filtra no banco
    tipo_selecionado = request.GET.get('filtro', 'disponivel')

    relatorio_final = obter_dados_filtrados([tipo_selecionado])
    
    data_inicio = request.GET.get('data_inicio')
    data_fim = request.GET.get('data_fim')
    
    if data_inicio and data_fim:
        estatisticas = obter_estatisticas_periodo(data_inicio, data_fim)
    else:
        estatisticas = {'RETIRADA': 0, 'DEVOLVIDO': 0, 'EM_ANALISE': 0, 'CONCLUIDO': 0}
    
    
    
  
    return render(request, 'tecnico/relatorio_tecnico.html', {
        'relatorio': relatorio_final,
        'totais': totais,
        'dados_grafico': dados_grafico,
        'itens_levados': itens_levados,
        'soma_total_levados': soma_total_levados,
        'relatorio': relatorio_final,
        'tipo_selecionado': tipo_selecionado,
        'estatisticas': estatisticas
    })



#----------------------------------------------------------------
#      REGISTRAR FUNCIONARIOS
#----------------------------------------------------------------


@login_required
def registrar_funcionario(request):
    if not getattr(request.user, 'is_tecnico', False):
        messages.error(request, "Acesso negado.")
        return redirect('home')

    if request.method == 'POST':
        # 1. Coleta os dados básicos para a Conta
        nome_completo = f"{request.POST.get('first_name')} {request.POST.get('last_name')}"
        email = request.POST.get('email')
        matricula = request.POST.get('matricula')
        senha = request.POST.get('senha')
        
        # 2. Coleta dados para o Perfil (PIN, nome, sobrenome)
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        pin = request.POST.get('pin')
        cargo = request.POST.get('cargo')

        # Gera um UUID de 16 caracteres para o nomeUsuario, garantindo unicidade
        novo_uuid = str(uuid.uuid4())[:16]

        # 3. Cria o usuário base usando APENAS o que o Manager aceita
        usuario = Conta.objects.create_user(
            nomeUsuario=novo_uuid, # Usando o UUID aqui
            email=email,
            matricula=matricula,
            password=senha
        )

       
        if cargo == 'atendente':
            usuario.is_atendente = True
            Atendente.objects.create(usuario=usuario, pin=pin, first_name=first_name, last_name=last_name)
        
        elif cargo == 'professor':
            usuario.is_professor = True
            Professor.objects.create(usuario=usuario, first_name=first_name, last_name=last_name)
            
        elif cargo == 'tecnico':
            usuario.is_tecnico = True
            Tecnico.objects.create(usuario=usuario, pin=pin, first_name=first_name, last_name=last_name)
            
        usuario.save()
        messages.success(request, f"Funcionário {first_name} registrado com sucesso!")
        return redirect('registrar_funcionario')

    return render(request, 'tecnico/registrar_usuario.html')


