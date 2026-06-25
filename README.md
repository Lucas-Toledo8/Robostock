
## Sobre o Projeto: RoboStock

O **RoboStock** é uma plataforma de gestão inteligente desenvolvida para otimizar o ecossistema de robótica em laboratórios acadêmicos. Mais do que um simples controle de estoque, o sistema atua como uma **biblioteca de recursos tecnológicos**, servindo como uma ponte essencial entre a infraestrutura do laboratório e a comunidade acadêmica.

### O Propósito

Em um cenário onde a prática é fundamental para o aprendizado em engenharia e tecnologia, o RoboStock facilita o acesso gratuito a componentes críticos — como microcontroladores, sensores e atuadores. Nosso objetivo é democratizar a pesquisa e o desenvolvimento, permitindo que alunos e professores encontrem, reservem e utilizem componentes de forma organizada e rastreável.

### Principais Pilares

* **Gestão Acadêmica e de Pesquisa:** Apoiar projetos de extensão, aulas práticas e pesquisas acadêmicas, garantindo que o hardware necessário esteja disponível e em condições de uso.
* **Transparência e Rastreabilidade:** Através do controle em tempo real (via QR Code e medições de integridade), o sistema garante que a integridade dos kits tecnológicos seja preservada desde o check-out até a devolução.
* **Eficiência Operacional:** Automatizar o ciclo de vida dos componentes, permitindo que técnicos de laboratório e gestores tenham uma visão clara da disponibilidade e do estado de manutenção de cada item, sem a burocracia de processos manuais.



## Arquitetura do Sistema

O RoboStock foi construído utilizando tecnologias modernas e escaláveis, garantindo que o sistema seja rápido, seguro e capaz de operar eficientemente em ambiente de Intranet.

### Tecnologias Utilizadas

* **Django (Backend):** O núcleo do nosso servidor. Escolhemos o Django pela sua segurança nativa e facilidade na gestão de usuários, permitindo a separação clara de permissões entre alunos, professores e técnicos.


* **Bootstrap (Frontend):** Responsável pela interface do usuário. Utilizamos o Bootstrap para garantir que o sistema seja responsivo e intuitivo, facilitando a interação dos alunos e professores com o inventário em diferentes dispositivos.


* **PostgreSQL (Banco de Dados):** O motor de persistência de dados. Utilizado pela sua robustez e capacidade de lidar com relacionamentos complexos entre itens, reservas e usuários.


* **Celery (Agendador Assíncrono):** Essencial para o processamento de tarefas em segundo plano. O Celery cuida de operações que não precisam ser imediatas, evitando gargalos e mantendo o sistema ágil para o usuário final.


* **Redis (Notificações e Atualizações):** Atua como o "mensageiro" do sistema. Utilizamos o Redis para processar notificações em tempo real e para garantir que as atualizações de blocos e elementos da interface ocorram de forma instantânea, sem a necessidade de recarregar a página constantemente.


* **Docker:** Utilizamos o Docker para padronizar o ambiente de execução. Ele encapsula o servidor Django, o banco de dados e os serviços de cache em containers, garantindo que as dependências do projeto sejam as mesmas em qualquer máquina, seja no desenvolvimento local ou no servidor de produção Debian do laboratório.


* **Docker Compose:** Gerenciamos a orquestração dos serviços (Django + Postgres + Redis) através do `docker-compose`. Isso simplifica o processo de levantar todo o ecossistema do projeto com um único comando, garantindo que o banco de dados e o worker do Celery estejam sempre sincronizados com a aplicação principal.



## Estrutura do Projeto

O projeto **RoboStock** foi organizado para separar claramente a lógica de negócio (backend), a interface de usuário (frontend) e o armazenamento de ativos (dados).



```text
ROBOSTOCK/
├── backend/                # Lógica principal do sistema (Django Apps)
│   ├── carrinho/           # Gestão de itens reservados
│   ├── categoria/          # Categorização dos componentes
│   ├── contas/             # Autenticação e perfis de usuário
│   ├── core/               # Configurações globais e roteamento (settings.py)
│   ├── produto/            # Inventário e cadastro de componentes
│   ├── reserva/            # Fluxo de reservas e agendamentos
│   ├── scripts/            # Scripts de automação e suporte
│   ├── usuarios/           # Modelos e views específicos de alunos/professores
│   ├── Dockerfile          # Configuração do container do backend
│   ├── manage.py           # CLI do Django
│   └── requirements.txt    # Dependências do projeto
│
├── dados/                  # Persistência de arquivos
│   └── media/              # Uploads de fotos (componentes e usuários)
│
├── docs/                   # Documentação do projeto (Documento de Visão, etc.)
│
├── frontend/               # Camada de apresentação
│   ├── static/             # Assets (CSS Bootstrap, JS, Imagens)
│   └── templates/          # Estrutura HTML das páginas
│
├── .env                    # Variáveis de ambiente (segredo)
├── .gitignore              # Arquivos ignorados pelo Git
├── docker-compose.yml      # Orquestração de containers (Django/Postgres/Redis)
└── README.md               # Documentação principal do projeto

```

### Visão Geral da Estrutura

* **`/backend`**: O coração do sistema. Contém o código-fonte em Django, organizado em aplicações modulares:
* `carrinho`, `categoria`, `produto`, `reserva`, `contas`, `usuarios`: Apps específicos que cuidam das funcionalidades do sistema, desde o controle de inventário até a gestão de permissões dos usuários (Alunos, Professores e Técnicos).
* `core`: O núcleo do projeto, onde residem as configurações globais (`settings.py`), o roteamento principal (`urls.py`) e a configuração do Celery.
* `scripts`: Scripts de suporte e automação para manutenção do sistema.


* **`/frontend`**: Responsável pela camada de apresentação.
* `static`: Armazena arquivos estáticos como CSS (Bootstrap), imagens e scripts JavaScript.
* `templates`: Contém os arquivos HTML (a estrutura das páginas) que compõem a interface acessível por alunos e professores.


* **`/dados`**: Camada de persistência de arquivos.
* `media`: Armazena arquivos enviados pelos usuários, como fotos de perfil ou fotos de componentes do inventário.


* **Raiz do Projeto**:
* `Dockerfile` e `docker-compose.yml`: Arquivos essenciais para a infraestrutura Docker, permitindo a conteinerização do sistema e de suas dependências (PostgreSQL, Redis).
* `manage.py`: Utilitário de linha de comando do Django para gerenciar tarefas administrativas.
* `requirements.txt`: Lista de todas as dependências Python necessárias para rodar o projeto.



---
