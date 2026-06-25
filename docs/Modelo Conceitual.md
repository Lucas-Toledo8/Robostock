# Modelo Conceitual

[![](https://img.plantuml.biz/plantuml/svg/ZLHDJzj04BrRydyO-T9IDHADb0j2Y2Y4rcfI8HEgtj2oEvWHzgxPZqW8-36eXufprL_WFzRTn2IsAQYNQFtspSjxixDxQ2pJrfL575co1S9S2ImKJ9JaIDQnOWyoTQ5EhUBNC83FQ6pzKu50IEKIfQqVDQauYgDteUQISgTP_Ql-WmO2zSaIPmOgfXduAcAvPYMB8tDDCe0bp4YYlQqGbBPNNkcAl3OdpGiCiluloDv2Cc4MSwM99U3rDbzm5qS07u34ETzWUt0wpTBn3FRtJxuU70J6O11-fIhHxtuVPvClu-pzfztTdG2RmkKzs9UUIRfn6CeVsaPEj1BEgfMDPjqoKJN8gnPwHjDl2qyvRYWzVyF6dq33jUzZa5rCVom2LcdauVjeEadduvat_H66_qepxAVn7agMOzdcZ4OxlPYfnVAO3F5rqkrdAopPbShhIRVTwERaIb2kpczqoyFeXKq_cjQPJfI-opFZc9-_bSLctVBd6kI_vs6qxZUMZ8eUtlDcgL9lEilGe5wkfxLPjvpf1dchULlttUPj6z_51RFC2rlIJ0Jbe_5YkaZdqysUmAKgt7gCsfkN95b1WWdi7iUg5VuGXEgKhYVmONtdComO9oLPwOCh0nVCe2ym85cerSxwzm2A-dVkvpUEjlVs_dumK7UR6xG7YNyQNCMIE7h66afhz3ohKiOu0YTNXesdFvzxGyyshKsCAeYJ3PejaPUy-WcQ0n4g2RaEKGh_9lu5)](https://editor.plantuml.com/uml/ZLHDJzj04BrRydyO-T9IDHADb0j2Y2Y4rcfI8HEgtj2oEvWHzgxPZqW8-36eXufprL_WFzRTn2IsAQYNQFtspSjxixDxQ2pJrfL575co1S9S2ImKJ9JaIDQnOWyoTQ5EhUBNC83FQ6pzKu50IEKIfQqVDQauYgDteUQISgTP_Ql-WmO2zSaIPmOgfXduAcAvPYMB8tDDCe0bp4YYlQqGbBPNNkcAl3OdpGiCiluloDv2Cc4MSwM99U3rDbzm5qS07u34ETzWUt0wpTBn3FRtJxuU70J6O11-fIhHxtuVPvClu-pzfztTdG2RmkKzs9UUIRfn6CeVsaPEj1BEgfMDPjqoKJN8gnPwHjDl2qyvRYWzVyF6dq33jUzZa5rCVom2LcdauVjeEadduvat_H66_qepxAVn7agMOzdcZ4OxlPYfnVAO3F5rqkrdAopPbShhIRVTwERaIb2kpczqoyFeXKq_cjQPJfI-opFZc9-_bSLctVBd6kI_vs6qxZUMZ8eUtlDcgL9lEilGe5wkfxLPjvpf1dchULlttUPj6z_51RFC2rlIJ0Jbe_5YkaZdqysUmAKgt7gCsfkN95b1WWdi7iUg5VuGXEgKhYVmONtdComO9oLPwOCh0nVCe2ym85cerSxwzm2A-dVkvpUEjlVs_dumK7UR6xG7YNyQNCMIE7h66afhz3ohKiOu0YTNXesdFvzxGyyshKsCAeYJ3PejaPUy-WcQ0n4g2RaEKGh_9lu5)

## Modelo Logico

### 1. Tabela: Categoria

* `id_categoria`: SERIAL (PK)
* `nome`: VARCHAR(100)
* `slug`: VARCHAR(100) (Único)

### 2. Tabela: Produto

* `id_produto`: SERIAL (PK)
* `id_categoria`: INT (FK -> Categoria)
* `nome`: VARCHAR(200)
* `descricao`: TEXT
* `preco`: DECIMAL(10, 2)
* `slug`: VARCHAR(200) (Único)
* `imagem`: VARCHAR(255) (Caminho do arquivo)

### 3. Tabela: ItemFisico

* `id_item`: SERIAL (PK)
* `id_produto`: INT (FK -> Produto)
* `codigo_qr`: VARCHAR(50) (Único)
* `status`: VARCHAR(20) (Valores: 'Disponível', 'Ocupado', 'Defeito')

### 4. Tabela: Usuario

* `id_usuario`: SERIAL (PK)
* `nome`: VARCHAR(150)
* `email`: VARCHAR(150) (Único - Domínio institucional)
* `tipo`: VARCHAR(20) (Valores: 'Aluno', 'Professor', 'Técnico')

### 5. Tabela: Reserva

* `id_reserva`: SERIAL (PK)
* `id_usuario`: INT (FK -> Usuario)
* `id_item`: INT (FK -> ItemFisico)
* `data_retirada`: DATETIME
* `data_devolucao`: DATETIME
* `finalidade`: VARCHAR(50) (Valores: 'Aula', 'Pesquisa')
* `estado_devolucao`: TEXT (Relatório de Condição - RF004)

---
