# Guia de Execução — FORZY Digital Twin QML Sprint 3

Este guia existe para que qualquer integrante do grupo consiga abrir, instalar, validar, executar e demonstrar o projeto sem depender do histórico da conversa.

## Pré-requisitos

- macOS ou Linux;
- Python 3.10 recomendado;
- Cursor ou VS Code;
- conexão com internet durante a primeira instalação de dependências;
- duas janelas de terminal para API + Dashboard.

## Etapa 1 — abrir a pasta correta

Abra `FORZY_SPRINT3_QML` como raiz do workspace. Não abra apenas `app/` ou `dashboard/`.

## Etapa 2 — criar ambiente

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip wheel
python -m pip install "setuptools<82"
python -m pip install -r requirements.txt
```

O prompt deve começar com `(.venv)`.

## Etapa 3 — validar o CSV real

```bash
python scripts/validate_forzy_data.py
```

Esperado: `7183` leituras, zero valores numéricos ausentes e período de 19/05/2026.

## Etapa 4 — smoke test

```bash
python scripts/smoke_test.py
```

Esperado: `6/6 checks aprovados`.

## Etapa 5 — validar Qiskit de forma estrita

```bash
export FORZY_QUANTUM_BACKEND=qiskit
python scripts/smoke_test.py
```

Se falhar por import, confirme:

```bash
python -c "import qiskit, qiskit_aer; print(qiskit.__version__, qiskit_aer.__version__)"
```

O backend retornado pela API deve conter `Qiskit AerSimulator(statevector)`.

## Etapa 6 — API

```bash
python run_api.py
```

Não feche esse terminal. Abra `http://127.0.0.1:8000/docs`.

## Etapa 7 — Dashboard

Em outro terminal:

```bash
source .venv/bin/activate
streamlit run dashboard/app.py
```

Abra `http://localhost:8501`.

## Etapa 8 — demonstração

Na aba **Digital Twin FORZY real**:

1. mostre as 7.183 leituras;
2. navegue pelos gráficos de dois canais;
3. escolha um índice;
4. execute `compare`;
5. abra `Rastreabilidade do adaptador de dados`.

Na aba **Laboratório híbrido**:

1. use o contrato completo do Sprint 2;
2. escolha `Comparar`;
3. mostre status, risco, confiança, latência e backend;
4. compare clássico e QML.

## Etapa 9 — benchmark

```bash
python scripts/benchmark.py
```

Use `results/benchmark_results.csv` para os números do relatório. Não preencha métricas manualmente.

## Etapa 10 — solução de problemas

### `parse error` no `.zshrc`

É um problema da configuração do shell, não do projeto. Se `python3 --version` e a ativação do `.venv` funcionarem, prossiga sem editar o `.zshrc` durante a entrega.

### `pytest` fica parado

Use:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest
```

ou o teste recomendado:

```bash
python scripts/smoke_test.py
```

### conflito `setuptools` / `torch`

Use:

```bash
python -m pip install --force-reinstall "setuptools<82"
```

### porta 8000 ocupada

Descubra o processo:

```bash
lsof -i :8000
```

Encerre o processo antigo ou altere a porta conscientemente.

## Checklist final de entrega

- API abre `/docs`;
- Dashboard abre sem erro;
- CSV real mostra 7.183 leituras;
- inferência clássica funciona;
- inferência QML mostra Qiskit Aer no backend;
- `compare` mostra os dois resultados;
- SQLite registra histórico;
- benchmark foi gerado;
- prints foram capturados;
- relatório não afirma vantagem quântica sem evidência;
- autorização para publicar o CSV real foi confirmada antes do GitHub.
