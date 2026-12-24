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
5. O histórico é agrupado por combustível e calcula `distância total / litros
   totais` para cada um.
6. A calculadora usa o preço atual informado e estima o custo por km para
   recomendar o combustível mais econômico.
7. A página de consumo também possui uma aba para cadastrar abastecimentos e
   uma lista com edição e exclusão por ícones.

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

As abas da página são:

- **Histórico**: análise de consumo, comparação por combustível e lista de
  abastecimentos;
- **Cadastrar abastecimento**: formulário com data, combustível, litros, preço
  por litro, valor total, hodômetro e indicação de tanque cheio.

Na lista de abastecimentos, use `✏️` para editar e `🗑️` para excluir um
registro.

### Consumo por intervalo

Cada linha da tabela representa o intervalo entre abastecimentos com tanque
cheio e exibe:

- combustível;
- abastecimento inicial e final;
- litros totais do intervalo;
- distância percorrida;
- consumo do intervalo em km/L.

### Histórico por combustível

O histórico é separado por combustível e usa:

```text
consumo histórico do combustível = distância total / litros totais
```

Veículos com apenas um combustível válido não entram na análise comparativa.

### Comparação e ponto de equilíbrio

Informe o preço atual por litro para cada combustível histórico. O sistema
calcula:

```text
custo projetado por km = preço atual por litro / km/L histórico
```

A recomendação escolhe o menor custo projetado por km. O ponto de equilíbrio
informa quanto o combustível alternativo precisa custar para o recomendado
continuar valendo a pena, incluindo a diferença mínima por litro. Por exemplo,
se o alternativo pode custar até R$ 0,40/L menos e ainda empatar, essa margem é
mostrada na tela.

## Testes

```bash
PYTHONPATH=. uv run --offline --cache-dir /private/tmp/car-manager-uv-cache pytest -q
```
