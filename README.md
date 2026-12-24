# Car Manager

Aplicação local para cadastro de veículos, registro de abastecimentos,
manutenções e acompanhamento financeiro por veículo.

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
8. A página **Financeiro** consolida abastecimentos, manutenções e despesas
   adicionais sem duplicar os registros dos módulos de origem.

## Diagrama do projeto

O desenho abaixo foi gerado pelo Archify e mostra o fluxo do módulo Financeiro,
os componentes Streamlit, o serviço de consolidação e as fontes de dados:

[Abrir o diagrama interativo do módulo Financeiro](.archify/architecture-car-manager-finance-20261224-120000/car-manager-finance.html)

O arquivo-fonte do diagrama está em
`.archify/architecture-car-manager-finance-20261224-120000/candidate.json`.

> A validação estrutural e a entrega HTML foram concluídas. A exportação estática
> para SVG e a inspeção automática pelo Chrome dependem do DevTools do navegador;
> neste ambiente o pipe do Chrome encerrou antes da inspeção.

## Estrutura

```text
.
├── app.py                         # Interface Streamlit e navegação
├── database/
│   ├── connection.py              # Conexão com o SQLite
│   ├── create_table.py            # Criação e reset das tabelas
│   ├── vehicle_repository.py      # CRUD de veículos
│   ├── fuel_refill_repository.py  # CRUD e cálculo de consumo
│   └── expense_repository.py      # CRUD de despesas adicionais
├── services/
│   └── finance/finance_service.py # Consolidação e indicadores financeiros
├── pages/
│   └── finance.py                 # Página Financeiro
├── components/finance/            # Dashboard, formulário, histórico e gráficos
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

## Módulo Financeiro

Na opção **Financeiro** do menu lateral, selecione o veículo e, opcionalmente,
um período. A página possui três abas:

- **Visão geral**: total gasto, combustível, manutenção, despesas adicionais,
  média mensal e custos por quilômetro.
- **Histórico**: movimentações consolidadas com filtros por origem e categoria.
  Abastecimentos e manutenções são somente consulta; despesas adicionais podem
  ser cadastradas, editadas e excluídas com confirmação.
- **Análises**: distribuição dos gastos, evolução mensal, gastos por categoria
  e comparação entre dois períodos.

O custo total por km considera combustível, manutenção e despesas adicionais.
O custo operacional por km considera somente combustível e manutenção. Quando
não existe distância válida no período, o indicador aparece como **Não
disponível**.

As despesas adicionais ficam na tabela `expenses`, vinculadas ao veículo e com
valor maior que zero. O serviço financeiro consulta diretamente as tabelas
`fuel_refills` e `maintenance_records`, preservando cada módulo como fonte de
origem e evitando duplicidade nos totais.

## Testes

```bash
PYTHONPATH=. uv run --offline --cache-dir /private/tmp/car-manager-uv-cache pytest -q
```
