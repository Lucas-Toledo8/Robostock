from celery import shared_task
from django.utils import timezone
from .models import OrcamentoReserva  # CORREÇÃO: Importando o modelo novo correto
from .redis_notificar import notificar_mudanca_status

@shared_task
def verificar_prazos_reservas():
    """
    Varre o banco de dados procurando reservas PENDENTES
    que estouraram a data_limite_retirada, expira-as e devolve o estoque.
    """
    agora = timezone.now()
    
   # Busca todas as reservas PENDENTES que já passaram do prazo
    pedidos_expirados = OrcamentoReserva.objects.filter(
        status='PENDENTE',
        data_limite_retirada__lt=agora
    )
    
    if not pedidos_expirados.exists():
        return "Nenhuma reserva pendente expirou neste minuto."

    contador = 0
    for orcamento in pedidos_expirados:
        # Só devolvemos o estoque se o status anterior era 'PENDENTE'
        if orcamento.status == 'PENDENTE':
            for item in orcamento.itens.all():
                item.produto.estoque += item.quantidade  
                item.produto.save()
        
        # Altera o estado do recibo para EXPIRADO
        orcamento.status = 'EXPIRADO'
        orcamento.save()
        contador += 1
        notificar_mudanca_status('EXPIRADO')
        
    return f"Sucesso: {contador} reserva(s) foram movidas para EXPIRADO e o estoque foi restaurado."

@shared_task
def verificar_tempo_limite_orcamento_aberto(orcamento_id):
    """
    Roda em background após o countdown (15s ou 15min). Se o orçamento continuar 'ABERTO',
    muda o status para 'CANCELADO'. Se já mudou para PENDENTE, não faz nada!
    """
    try:
        
        orcamento = OrcamentoReserva.objects.get(id=orcamento_id)
        
        
        if orcamento.status == 'ABERTO':
            orcamento.status = 'CANCELADO'
            orcamento.save()
            return f"Orçamento {orcamento.codigo_orcamento} cancelado por estourar o tempo limite."
        
        return f"Orçamento {orcamento.codigo_orcamento} ignorado pelo Celery pois o status já era {orcamento.status}."
            
    except OrcamentoReserva.DoesNotExist:
        return f"Erro: Orçamento com ID {orcamento_id} não foi encontrado."