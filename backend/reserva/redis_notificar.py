# reserva/redis_notificar.py
import redis



redis_client = redis.Redis(host='redis', port=6379, db=0, decode_responses=True)


def notificar_mudanca_status(status_nome):
    """
    Incrementa um contador específico para o status alterado.
    Ex: 'versao_PENDENTE', 'versao_EM_ATENDIMENTO', 'versao_RETIRADO'...
    """
    try:
        # Padroniza o nome da chave em maiúsculas para evitar erros
        chave = f"versao_{status_nome.upper()}"
        redis_client.incr(chave)
        print(f"Redis: Alarme do status {status_nome} incrementado!")
    except Exception as e:
        print(f"Erro ao conectar ou incrementar o Redis: {e}")