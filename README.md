# FORZY — Digital Twin Industrial | Sprint 3

## 🔗 Repositório oficial

GitHub do projeto:

https://github.com/pedrolmu/forzy-sprint3-qml-digital-twin

**Disciplina:** Computação Quântica e IA  
**Entrega:** Sprint 3 — Integração do QML ao Digital Twin (produto funcional)  
**Cliente:** FORZY  
**Grupo:** Mythos  

## Integrantes

- Nicolas Lemos Ribeiro — RM 553273
- Ricardo de Paiva Melo — RM 565522
- Luís Fernando de Oliveira Salgado — RM 561401
- Pedro Leal Murad — RM 565460
- Murilo Benhossi — RM 562358
- Jonas Alaf — RM 566479

## Objetivo

Produto end-to-end que conecta **dados reais da FORZY**, o pipeline consolidado dos Sprints 1/2, inferência clássica e QML, API REST, persistência SQLite e dashboard de Digital Twin.

## Arquitetura

```mermaid
flowchart LR
    A[CSV real FORZY / IoT] --> B[Parser de ingestão]
    B --> C[Digital Twin - leituras reais]
    B --> D[Adaptador rastreável Sprint 2]
    E[Contrato completo Sprint 2] --> F[Feature engineering]
    D --> F
    F --> G[MinMax -pi a pi]
    G --> H[PCA - 4 componentes]
    H --> I{Hybrid Engine}
    I --> J[Random Forest + Gradient Boosting]
    I --> K[Quantum Kernel - 4 qubits]
    K --> L[Qiskit AerSimulator]
    J --> M[FastAPI]
    L --> M
    M --> N[(SQLite)]
    M --> O[Streamlit Digital Twin]
```

O motor híbrido oferece três modos: `classical`, `quantum` e `compare`. A API persiste cada inferência (modelo, backend, risco, confiança, latência) e o Streamlit consome esses endpoints.

## Dados reais FORZY

O CSV em `data/forzy_real.csv` contém timestamp e dois canais/portas com **velocidade, aceleração e temperatura** (**7.183 leituras válidas**). O arquivo original é preservado; o parser trata o cabeçalho industrial em múltiplas linhas com separador `;`.

O CSV **não** fornece tensão, corrente, RPM, pressão, eficiência, THD ou corrente de partida, grandezas usadas no pipeline do Sprint 2. O sistema **não inventa** que essas grandezas foram medidas.

## Pipeline de dados

Para demonstrar a inferência integrada do modelo legado sobre uma leitura FORZY, existe um adaptador governado:

- `temperatura_C` recebe a maior temperatura observada entre as duas portas (medida real);
- `vibracao_mm_s` recebe a maior velocidade da fonte como **proxy experimental**;
- features ausentes recebem valores nominais de referência do Sprint 2;
- a resposta da API inclui `data_adapter` com procedência, campos medidos, campos nominais e aviso de governança.

Essa inferência é **demonstração de compatibilidade de integração**, não um diagnóstico de produção.

O pipeline legado do Sprint 2 usa 5.200 amostras, `MinMaxScaler[-π, π]` e `PCA(4)`. Se `data/forzy_sensor_data.csv` não existir, o treinamento clássico pode gerá-lo a partir da lógica do notebook do Sprint 2. Os artefatos já treinados estão em `models/`.

## Inferência clássica

Baseline em CPU com scikit-learn:

- Random Forest para anomalia;
- Gradient Boosting para classe de manutenção (`NORMAL` / `ALERTA` / `CRITICO`);
- features transformadas pelo scaler e PCA persistidos em `models/`.

## Inferência quântica

Quando Qiskit e Qiskit Aer estão instalados, o motor QML executa de fato:

- **4 qubits**;
- **ZZFeatureMap** (`reps=2`, entrelaçamento linear);
- **Qiskit AerSimulator(method="statevector")**;
- kernel de fidelidade `|<ψ(x)|ψ(y)>|²` alimentando SVC com kernel pré-computado.

O artefato `models/quantum_training.npz` contém a amostra de treino do kernel (120 pontos por tarefa). O fit do kernel é cacheado em `models/quantum_fit.joblib` para não repetir a simulação Aer a cada inicialização.

Sem Qiskit/Aer, há um **fallback local NumPy explicitamente identificado** (não é rotulado como Qiskit), para o produto continuar demonstrável.

Variável de ambiente:

```text
FORZY_QUANTUM_BACKEND=auto      # padrão: Aer se disponível; senão fallback
FORZY_QUANTUM_BACKEND=qiskit    # exige Qiskit + Aer
FORZY_QUANTUM_BACKEND=fallback  # força emulador local
```

No resultado de uma inferência quântica, confirme:

```text
backend = Qiskit AerSimulator(statevector) + ZZFeatureMap
qubits = 4
```

## Inferência híbrida / Compare

No modo `compare`, o **clássico permanece a decisão operacional primária** (menor custo e latência). O QML atua como **segunda opinião experimental**. Concordância e latências de ambos os motores são devolvidas na mesma resposta. Nenhuma vantagem quântica é afirmada sem benchmark.

## Estrutura do projeto

```text
FORZY_SPRINT3_QML/
├── app/
│   ├── api/                 # FastAPI
│   ├── core/                # config e schemas
│   ├── database/            # SQLite
│   ├── inference/           # clássico, QML e engine híbrida
│   └── ingestion/           # parser do CSV real FORZY
├── dashboard/               # Streamlit Digital Twin
├── data/
│   └── forzy_real.csv       # CSV real fornecido pela FORZY
├── docs/
├── models/                  # scaler, PCA, RF/GB e artefatos QML
├── notebooks/               # notebook-base do Sprint 2
├── results/                 # benchmark gerado localmente (CSV ignorado no Git)
├── scripts/
├── tests/
├── requirements.txt
├── setup_mac.sh
├── start_api.sh
├── start_dashboard.sh
├── run_api.py
└── README.md
```

## Instalação no macOS

Use **Python 3.10.x** (ambiente validado: 3.10.12). Evite forçar `scikit-learn==1.8.0` em Python 3.10; o projeto usa uma faixa compatível com os artefatos em `models/`.

Se o projeto estiver no **Desktop com iCloud**, a pasta `.venv` pode ser evictada. O `setup_mac.sh` cria `.venv.nosync` (fora da sincronização) e aponta `.venv` para ela.

Configuração automática:

```bash
chmod +x setup_mac.sh start_api.sh start_dashboard.sh
./setup_mac.sh
```

Configuração manual:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip wheel
python -m pip install "setuptools<82"
python -m pip install -r requirements.txt
```

Valide os dados e o produto:

```bash
python scripts/validate_forzy_data.py
python scripts/smoke_test.py
```

Resultado esperado do smoke test: `6/6 checks aprovados`.

Sempre use o interpretador da venv do projeto:

```bash
./.venv/bin/python
```

## Como iniciar a API

Em um terminal dedicado:

```bash
./start_api.sh
```

Equivalente: `./.venv/bin/python run_api.py`.

Não use `uvicorn api.main:app` a partir da raiz; a aplicação está em `app/`.

## Como iniciar o Dashboard

Com a API já em execução, em **outro terminal**:

```bash
./start_dashboard.sh
```

Equivalente: `./.venv/bin/streamlit run dashboard/app.py`.

## URLs locais

- API: http://127.0.0.1:8000  
- Swagger: http://127.0.0.1:8000/docs  
- Dashboard: http://localhost:8501  

Endpoints principais: `GET /health`, `POST /predict`, `GET /history`, `GET /forzy/summary`, `GET /forzy/latest`, `GET /forzy/reading/{index}`, `GET /forzy/series`, `POST /forzy/predict/{index}`.

Se o terminal parecer parado após `Uvicorn running...` ou após o Streamlit exibir a URL, o servidor está ativo. Encerre com `Ctrl + C`.

## Modos disponíveis

| Modo | Comportamento |
|------|----------------|
| `classical` | Random Forest + Gradient Boosting (primário operacional) |
| `quantum` | Kernel QML 4 qubits no AerSimulator (ou fallback explícito) |
| `compare` | Executa os dois; clássico é o primário; QML é segunda opinião |

No dashboard (aba Digital Twin FORZY real ou Laboratório híbrido), selecione o modo e execute a inferência.

## Reprodutibilidade

- Python 3.10 e `requirements.txt` com faixas validadas no macOS (FastAPI, Uvicorn, Streamlit, NumPy, SciPy, scikit-learn, pandas, joblib, Qiskit, qiskit-aer).
- Artefatos em `models/` (scaler, PCA, RF, GB, amostra e fit do kernel QML).
- Seed 42 no pipeline de geração/treino.
- Testes: `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest` (evita plugins externos que possam travar o discovery).
- Benchmark: `python scripts/benchmark.py` → `results/benchmark_results.csv`.

Para evidência inequívoca do simulador na apresentação:

```bash
export FORZY_QUANTUM_BACKEND=qiskit
python scripts/smoke_test.py
```

## Limitações

- O QML é **experimental** e executado em **simulador quântico** (Aer statevector), não em hardware QPU.
- O CSV real não cobre o contrato completo de sensores do Sprint 2; valores nominais e o proxy de vibração são explícitos em `data_adapter`.
- Alertas apoiam a decisão humana; não comandam desligamento automático de equipamento crítico.
- Eventual dado pessoal de operador deve seguir finalidade, minimização, acesso restrito e retenção compatíveis com LGPD.
- Antes de publicar `data/forzy_real.csv` em repositório **público**, confirme a autorização do cliente/professor.

## Tecnologias

Python 3.10, FastAPI, Uvicorn, Streamlit, pandas, NumPy, SciPy, scikit-learn, joblib, Qiskit, Qiskit Aer, SQLite, pytest.

## Autores / Grupo

Grupo **Mythos** — integrantes e RMs listados no início deste README.
