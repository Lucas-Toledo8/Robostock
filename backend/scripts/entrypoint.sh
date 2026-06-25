#!/bin/bash
set -e

echo "Aguardando banco de dados PostgreSQL..."
python -c """
import socket
import os
import time

host = os.environ.get('POSTGRES_HOST', 'db')
port = int(os.environ.get('POSTGRES_PORT', 5432))

print(f'Tentando conectar em {host}:{port}...')
start_time = time.time()

while True:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(2)
        s.connect((host, port))
        s.close()
        print('Banco de dados disponível!')
        break
    except Exception as e:
        if time.time() - start_time > 20:
            print('AVISO: Tempo limite esgotado esperando o banco. Tentando continuar...')
            break
        time.sleep(1)
"""

echo "Banco de dados disponível!"

# Executa o comando que vier do docker-compose.yml (Evita o travamento do Celery)
exec "$@"