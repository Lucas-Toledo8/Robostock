from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager

from django.utils.text import slugify
import uuid

# Create your models here.



class MyAccountManager(BaseUserManager):
    def create_user(self, email, matricula, nomeUsuario, password=None):
        if not email:
            raise ValueError('O usuário deve ter um endereço de email')
        user = self.model(
            email=self.normalize_email(email),
            matricula=matricula,
            nomeUsuario=nomeUsuario,
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, matricula, nomeUsuario, password):
        user = self.create_user(email, matricula, nomeUsuario, password)
        user.is_admin = True
        user.is_staff = True
        user.is_superadmin = True
        user.save(using=self._db)
        return user

class Conta(AbstractBaseUser):
    email = models.EmailField(max_length=100, unique=True)
    matricula = models.CharField(max_length=25, unique=True)
    nomeUsuario = models.CharField(max_length=250, unique=True)
    
    is_admin = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_superadmin = models.BooleanField(default=False)
    
    is_atendente = models.BooleanField(default=False) 
    is_tecnico = models.BooleanField(default=False)    
    is_professor = models.BooleanField(default=False)

    USERNAME_FIELD = 'email' # O campo principal de login
    REQUIRED_FIELDS = ['matricula', 'nomeUsuario'] 
    objects = MyAccountManager()

    def __str__(self):
        return f"{self.matricula} - {self.email}"

   
    def has_perm(self, perm, obj=None): return self.is_admin
    def has_module_perms(self, add_label): return True

