from django.contrib.auth.backends import ModelBackend
from django.db.models import Q

from .models import Conta

class EmailOrMatriculaBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        try:
            # Busca pelo e-mail ou pela matrícula
            user = Conta.objects.get(Q(email=username) | Q(matricula=username))
        except Conta.DoesNotExist:
            return None

        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None