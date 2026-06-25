FROM python:3.11-slim


ENV LANG c.UTF-8
ENV LC_ALL c.UTF-8

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# O container cria e entra na pasta /backend
WORKDIR /backend

# Instala as dependências necessárias para o driver do Postgres
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --upgrade pip
COPY requirements.txt /backend/
RUN pip install -r requirements.txt

# CORREÇÃO: Comando unificado na mesma linha com espaço
COPY . /backend/

# Dá permissão de execução ao script de entrada
RUN chmod +x /backend/scripts/entrypoint.sh

EXPOSE 8000