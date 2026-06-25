import os
from django.db import models
from contas.models import Conta


def upload_path_per_user(instance, filename):
    cargo = instance.cargo
    # Acede à matrícula através do relacionamento com a Conta
    user_matricula = instance.usuario.matricula
    return os.path.join('users', cargo, str(user_matricula), filename)



#---------------------------------------------------------------
#       PERFIL USUARIO ALUNO
#---------------------------------------------------------------


class Aluno(models.Model):
    
    # Opções para o status do aluno (ajuda a padronizar no banco de dados)
    STATUS_CHOICES = [
        ('ATIVO', 'Ativo - Permitido fazer reservas'),
        ('BLOQUEADO', 'Bloqueado - Pontuação muito baixa'),
        ('ADVERTIDO', 'Advertido - Sob observação pelas normas'),
    ]
    
    # O Vínculo: Cada conta tem um perfil e cada perfil pertence a uma conta
    usuario = models.OneToOneField(Conta, on_delete=models.CASCADE, related_name='perfil_aluno')
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=65)
    telefone = models.CharField(max_length=15, null=True, blank=True)
    sexo = models.CharField(max_length=20, null=True, blank=True)
    cpf = models.CharField(max_length=14, unique=True, null=True, blank=True)
    data_nascimento = models.DateField(null=True, blank=True)
    
    cargo = models.CharField(max_length=50, default="Aluno")
    
    
    # ------------------ NOVOS CAMPOS DO ROBOSTOCK ------------------
    # O Score comportamental (começa perfeito em 100)
    score = models.IntegerField(default=100)
    
    # Status do aluno controlado pelo sistema com base na reputação
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='ATIVO')
    # ---------------------------------------------------------------
    
    profile_picture = models.ImageField(
        upload_to=upload_path_per_user, 
        default='users/profile_default/default_user.png',
        blank=True, 
        null=True
    )
    
    # Metadados
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)
        
    # No método __str__ do Aluno
    def __str__(self):
        # Ele busca a matrícula "atravessando" o túnel do OneToOneField
        return f"{self.usuario.matricula} - {self.first_name}"


#----------------------------------------------------------------
#       PERFIL USUARIO ATENDENTE
#----------------------------------------------------------------

class Atendente(models.Model):
    # Vinculo direto com a Conta base do app contas
    usuario = models.OneToOneField(Conta, on_delete=models.CASCADE, related_name='perfil_atendente')
    
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=65)
    
    cargo = models.CharField(max_length=50, default="Atendente")
    
    # PIN de 6 dígitos numéricos para assinar as operações fisicamente no balcão
    pin = models.CharField(
        max_length=6, 
        help_text="PIN de 6 dígitos numéricos para confirmação de transações"
    )
    
    profile_picture = models.ImageField(
        upload_to=upload_path_per_user, 
        default='users/profile_default/default_user.png',
        blank=True, 
        null=True
    )
    
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.usuario.matricula} - Atendente: {self.first_name}"

    @property
    def nome_completo(self):
        return f"{self.first_name} {self.last_name}"
        
    @property
    def identificacao_digital(self):
        """
        Gera a assinatura digital para o recibo PD: Iniciais + nomeUsuario (UUID de 16 caracteres)
        """
        inicial_p_nome = self.first_name[0].upper() if self.first_name else ""
        inicial_u_nome = self.last_name[0].upper() if self.last_name else ""
        
        # Puxa o UUID de 16 caracteres gerado no views.py da Conta
        uuid_conta = self.usuario.nomeUsuario 
        
        return f"{inicial_p_nome}{inicial_u_nome}-{uuid_conta}"
    
# ==========================================
#     PERFIL USUARIO TECNICO
# ==========================================   

class Tecnico(models.Model):
    usuario = models.OneToOneField(Conta, on_delete=models.CASCADE, related_name='perfil_tecnico')
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=65)
    cargo = models.CharField(max_length=50, default="Tecnico")
    criado_em = models.DateTimeField(auto_now_add=True)
    
    # PIN de segurança para o técnico dar o veredito/análise final das peças devolvidas
    pin = models.CharField(max_length=6, help_text="PIN de 6 dígitos numéricos para laudos e análise")
    
    profile_picture = models.ImageField(
        upload_to=upload_path_per_user, 
        default='users/profile_default/default_user.png',
        blank=True, 
        null=True
    )
    
    
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.usuario.matricula} - Técnico: {self.first_name}"

    @property
    def nome_completo(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def nomeUsuario(self):
        """ UUID de 16 caracteres para rotas e identificação """
        return self.usuario.nomeUsuario

    @property
    def identificacao_digital(self):
        """ Assinatura digital única para os laudos finais: TEC-Iniciais-UUID """
        if_p = self.first_name[0].upper() if self.first_name else ""
        if_u = self.last_name[0].upper() if self.last_name else ""
        return f"TEC-{if_p}{if_u}-{self.usuario.nomeUsuario}"


# ==========================================
#     PERFIL USUARIO PROFESSOR
# ==========================================
class Professor(models.Model):
    usuario = models.OneToOneField(Conta, on_delete=models.CASCADE, related_name='perfil_professor')
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=65)
    cargo = models.CharField(max_length=50, default="Professor")
    criado_em = models.DateTimeField(auto_now_add=True)


    profile_picture = models.ImageField(
        upload_to=upload_path_per_user, 
        default='users/profile_default/default_user.png',
        blank=True, 
        null=True
    )

    def __str__(self):
        return f"{self.usuario.matricula} - Prof: {self.first_name}"

    @property
    def nome_completo(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def nomeUsuario(self):
        """ Retorna o UUID de 16 caracteres da conta vinculada """
        return self.usuario.nomeUsuario

    @property
    def identificacao_digital(self):
        """ Ex: PROF-DB-4a8f9e2d1c3b5a7f """
        if_p = self.first_name[0].upper() if self.first_name else ""
        if_u = self.last_name[0].upper() if self.last_name else ""
        return f"PROF-{if_p}{if_u}-{self.usuario.nomeUsuario}"