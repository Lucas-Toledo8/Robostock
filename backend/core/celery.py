import os
from celery import Celery
from celery.schedules import crontab

# Define o módulo de configurações padrão do Django para o programa 'celery'.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

app = Celery('core')


app.config_from_object('django.conf:settings', namespace='CELERY')


app.autodiscover_tasks()

# Configuração do Cronômetro (Celery Beat)
app.conf.beat_schedule = {
    'verificar-prazos-reservas-a-cada-minuto': {
        'task': 'reserva.tasks.verificar_prazos_reservas',
        'schedule': 60.0,  # Executa a cada 60 segundos (1 minuto)
    },
}