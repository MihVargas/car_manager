# Car Manager

Aplicação local para cadastro de veículos, registro de abastecimentos e
acompanhamento de consumo médio em km/L.

## Visão geral

O projeto usa Streamlit como interface, repositórios Python para concentrar as
operações de dados e SQLite como armazenamento local.

### Fluxo principal

1. A aplicação inicia o banco chamando `create_tables()`.
2. A pessoa usuária cadastra e acompanha veículos pela lista principal.
3. Cada veículo possui ações de editar, excluir e abrir a página de consumo.
4. A página de consumo recebe o `vehicle_id`, consulta os abastecimentos e
   exibe os intervalos em uma tabela.
5. O cartão de histórico calcula `distância total / litros totais` sobre os
   intervalos encontrados.

## Diagrama do projeto

O desenho abaixo foi gerado pelo Archify a partir do código-fonte e mostra a
interface, os repositórios, a criação do schema e o banco SQLite:

[Abrir o diagrama interativo do projeto](.archify/architecture-car-manager-20261224-120000/car-manager-flow.html)

O arquivo-fonte do diagrama está em
`.archify/architecture-car-manager-20261224-120000/candidate.json`.

> A exportação estática para SVG depende de Chrome/Chromium. Neste ambiente o
> navegador não está instalado, então o README aponta para a versão HTML
> interativa gerada e verificada estruturalmente pelo Archify.

## Estrutura

```text
.
├── app.py                         # Interface Streamlit e navegação
├── database/
│   ├── connection.py              # Conexão com o SQLite
│   ├── create_table.py            # Criação e reset das tabelas
│   ├── vehicle_repository.py      # CRUD de veículos
│   └── fuel_refill_repository.py  # CRUD e cálculo de consumo
├── data/car_manager.db            # Banco SQLite local
└── pyproject.toml                 # Dependências do projeto
```

## Como executar

Requisitos: Python 3.12 ou superior e `uv`.

```bash
uv sync
uv run streamlit run app.py
```

Depois, abra o endereço informado pelo Streamlit no navegador.

## Consumo do veículo

Na página **Veículos**, use o botão **Consumo** da linha desejada. A tela não
possui um seletor separado: o veículo é identificado pelo botão acionado.

### Consumo por intervalo

Cada linha da tabela representa o intervalo entre abastecimentos com tanque
cheio e exibe:

- combustível;
- abastecimento inicial e final;
- litros totais do intervalo;
- distância percorrida;
- consumo do intervalo em km/L.

### Consumo histórico

O cartão histórico agrega os intervalos exibidos usando:

```text
consumo histórico = distância total / litros totais
```

Sem intervalos válidos, a aplicação informa que ainda não há dados suficientes.

## Testes

```bash
PYTHONPATH=. uv run --offline --cache-dir /private/tmp/car-manager-uv-cache pytest -q
```
