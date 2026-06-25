# contas/views.py
from usuarios.models import Aluno
from usuarios.views import registrarUsuarioAluno
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from .models import Conta
from datetime import date
from dateutil.relativedelta import relativedelta
from validate_docbr import CPF


def registrarUsuario(request):
    cpf_validator = CPF()

    if request.method == 'POST':
        
        # 1. PRIMEIRO: Coleta TODOS os dados do formulário
        senha = request.POST.get('password')
        confirmar_senha = request.POST.get('confirm_password')
        cpf_digitado = request.POST.get('cpf')
        data_nasc_str = request.POST.get('data_nascimento')
        email_digitado = request.POST.get('email')
        matricula_digitada = request.POST.get('matricula')
        
        # Criamos uma variável para controlar se houve qualquer erro
        tem_erro = False
        
        # --- NOVA VALIDAÇÃO: Duplicidade no Banco de Dados ---
        if Conta.objects.filter(email=email_digitado).exists():
            messages.error(request, "Este e-mail já está registrado!")
            tem_erro = True

        if Conta.objects.filter(matricula=matricula_digitada).exists():
            messages.error(request, "Esta matrícula já está registrada!")
            tem_erro = True

        if Aluno.objects.filter(cpf=cpf_digitado).exists():
            messages.error(request, "Este CPF já está registrado!")
            tem_erro = True
        
        # 2. Validação de Senha
        if senha != confirmar_senha:
            messages.error(request, "As senhas não coincidem!")
            tem_erro = True

        # 3. Validação de Idade (Mínimo 12 anos)
        if data_nasc_str:
            try:
                data_nascimento = date.fromisoformat(data_nasc_str)
                idade = relativedelta(date.today(), data_nascimento).years
                if idade < 12:
                    messages.error(request, "Você precisa ter no mínimo 12 anos.")
                    tem_erro = True
            except ValueError:
                messages.error(request, "Data de nascimento inválida.")
                tem_erro = True

        # 4. Validação de CPF
        '''''''''
        if not cpf_validator.validate(cpf_digitado):
            messages.error(request, "Este CPF não é válido!")
            tem_erro = True
        '''
        # 5. VERIFICAÇÃO FINAL: Se houve erro em qualquer etapa acima, para aqui
        if tem_erro:
            return redirect('registrar')

        # 6. Se passou em tudo, monta o dicionário para a fábrica
        dados_aluno = {
            'email': request.POST.get('email'),
            'matricula': request.POST.get('matricula'),
            'password': senha,
            'confirm_password': confirmar_senha,
            'first_name': request.POST.get('first_name').strip().title(),
            'last_name': request.POST.get('last_name').strip().title(),
            'telefone': request.POST.get('telefone'),
            'sexo': request.POST.get('sexo'),
            'cpf': cpf_digitado,
            'data_nascimento': data_nasc_str,
            'cargo': 'Aluno',
        }

        foto = request.FILES.get('profile_picture')
        if foto:
            dados_aluno['profile_picture'] = foto
                
        # 7. Executa a criação no banco de dados
        sucesso, mensagem = registrarUsuarioAluno(dados_aluno)

        if sucesso:
            messages.success(request, "Sua conta foi criada com sucesso!")
            
        else:
            messages.error(request, mensagem)
            return redirect('registrar')
            
    # Se for GET (abrir a página), exibe o formulário vazio
    return render(request, 'usuario/register.html')


def loginUsuario(request):
    # 1. Se o utilizador JÁ está logado e tenta aceder à página de login,
    # redireciona para o painel correto de acordo com o cargo dele.
    if request.user.is_authenticated:
        if getattr(request.user, 'is_atendente', False):
            return redirect('painel_atendente')
        elif getattr(request.user, 'is_tecnico', False):
            return redirect('painel_tecnico')
        else:
            return redirect('perfil', slug=request.user.nomeUsuario)

    if request.method == 'POST':
        identificador = request.POST.get('indentificador') 
        senha = request.POST.get('password')

        user = authenticate(request, username=identificador, password=senha)

        if user is not None:
            login(request, user)
            
            # 2. Redirecionamento logo após o login com sucesso:
            if getattr(user, 'is_atendente', False):
                return redirect('painel_atendente')
            elif getattr(user, 'is_tecnico', False):
                return redirect('painel_tecnico')
            else:
                
                return redirect('perfil', slug=user.nomeUsuario)
        else:
            messages.error(request, "Credenciais inválidas. Verifique seu e-mail/matrícula e senha.")
            return redirect('login')

    return render(request, 'usuario/signin.html')

def logoutUsuario(request):
    logout(request)
    return redirect('login')


@login_required
def perfilConta(request, slug):
    # 1. Busca a conta base pelo nomeUsuario (slug)
    usuario_alvo = get_object_or_404(Conta, nomeUsuario=slug)
    
    # 2. Prepara o contexto
    contexto = {
        'usuario': usuario_alvo,
        'perfil': getattr(usuario_alvo, 'perfil_aluno', None) 
    }

    return render(request, 'usuario/perfil.html', contexto)



@login_required
def painel_atendente(request):
    # Segurança: Garante que apenas atendentes acedem
    if not getattr(request.user, 'is_atendente', False):
        return redirect('login') 
        
    perfil = getattr(request.user, 'atendente', None)
    
    contexto = {
        'perfil': perfil,
        'usuario': request.user
    }
    
    return render(request, 'atendente/painel_atendente.html', contexto)


@login_required
def painel_tecnico(request):
    # Segurança: Garante que apenas técnicos acedem
    if not getattr(request.user, 'is_tecnico', False):
        return redirect('login')
        
    perfil = getattr(request.user, 'tecnico', None)
    
    contexto = {
        'perfil': perfil,
        'usuario': request.user
    }
    
    return render(request, 'tecnico/painel_tecnico.html', contexto)