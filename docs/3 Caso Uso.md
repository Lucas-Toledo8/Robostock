
# **RoboStock** - Caso de Uso

## Caso de Uso 01: Solicitar Reserva de Componentes

Este caso atende ao **RF003 (Gerenciar Reservas)**.

* **Ator Principal:** Aluno ou Professor.
* **Pré-condição:** O usuário deve estar autenticado com domínio institucional[cite: 50].
* **Fluxo Principal:**
    1. O usuário navega pelo catálogo de componentes (Categoria/Produto).
    2. O usuário seleciona o item desejado e clica em "Solicitar Reserva".
    3. O sistema solicita a data de retirada, data de devolução e a finalidade (Aula ou Pesquisa).
    4. O sistema verifica na tabela `ItemFisico` se há unidades com status "Disponível" para o período.
    5. O usuário confirma a operação e o sistema gera um registro na tabela `Reserva`.
* **Pós-condição:** Uma reserva é criada e o status do item é pré-atualizado para evitar conflitos.

---

## Caso de Uso 02: Realizar Empréstimo (Check-out) via QR Code

Este caso atende ao **RF001 (Gerenciar Empréstimos)** e ao **RF006 (Controle de Unidades Físicas)**.

* **Ator Principal:** Técnico (Validador) e Aluno (Solicitante).
* **Pré-condição:** Deve existir uma reserva ativa ou o item deve estar fisicamente disponível no laboratório.
* **Fluxo Principal:**
    1. O aluno apresenta o componente físico ao Técnico.
    2. O Técnico utiliza o sistema para ler o **QR Code** colado na unidade física[cite: 41].
    3. O sistema valida a integridade e o status do item em menos de 5 segundos (**RNF001**).
    4. O Técnico confirma a saída do material.
    5. O sistema atualiza o status do `ItemFisico` para "Ocupado" e vincula o empréstimo ao usuário.
* **Pós-condição:** O item é registrado como "Emprestado" e o cronômetro de devolução é iniciado.

---

## Caso de Uso 03: Registrar Devolução e Condição (Check-in)

Este caso atende ao **RF004 (Relatório de Condição)**.

* **Ator Principal:** Técnico.
* **Pré-condição:** O item deve estar com status "Ocupado" vinculado a um usuário.
* **Fluxo Principal:**
    1. O usuário entrega o componente no laboratório.
    2. O Técnico lê o QR Code do item para identificar a reserva correspondente.
    3. O Técnico realiza a inspeção visual e técnica do componente.
    4. No sistema, o Técnico marca o estado do item: "Funcional" ou "Com Defeito".
    5. O sistema encerra a reserva e atualiza o status do `ItemFisico` conforme a avaliação.
* **Pós-condição:** O estoque é atualizado em tempo real e o item volta a ficar disponível (ou vai para manutenção).

---
