# Relatório de Testes Técnicos — Sprint 3 FORZY

Data de validação: 20/08/2026.

## Resultado consolidado

| Componente | Resultado |
|---|---|
| Parser do CSV real FORZY | PASSOU |
| Quantidade de leituras válidas (7.183) | PASSOU |
| Integridade numérica do CSV (0 ausentes nas 6 séries) | PASSOU |
| Compilação Python de `app/`, `dashboard/`, `scripts/` e `tests/` | PASSOU |
| FastAPI `GET /health` | PASSOU |
| FastAPI `GET /forzy/summary` | PASSOU |
| FastAPI `GET /forzy/latest` | PASSOU |
| FastAPI `POST /predict` clássico | PASSOU |
| FastAPI `POST /forzy/predict/{index}` | PASSOU |
| Persistência SQLite `/history` | PASSOU |
| Pytest com autoload de plugins desativado | 4/4 PASSARAM |
| Smoke test independente de discovery do pytest | 6/6 PASSARAM |
| Servidor Uvicorn real em `127.0.0.1:8000` | PASSOU |
| Requisição HTTP real ao modo `compare` | PASSOU |
| Benchmark clássico/QML/fallback | PASSOU |
| Sintaxe dos scripts shell | PASSOU |
| Dashboard Streamlit | compilação Python PASSOU; execução depende do pacote Streamlit no ambiente local |
| Qiskit Aer estrito | código implementado e compilado; execução final deve ser comprovada no Mac com Qiskit/Aer instalado |

## Validação do CSV real

- linhas válidas: 7.183;
- início: 2026-05-19 11:46:10.921;
- fim: 2026-05-19 15:43:14.082;
- valores numéricos ausentes nas seis séries: 0.

Faixas observadas:

- Porta 1 velocidade: 0,03 a 7,46;
- Porta 1 aceleração: 0,00 a 0,58;
- Porta 1 temperatura: 27 a 46;
- Porta 2 velocidade: 0,03 a 7,73;
- Porta 2 aceleração: 0,00 a 0,60;
- Porta 2 temperatura: 33 a 47.

## Observação sobre Qiskit

O ambiente usado para montar o pacote não possui acesso externo ao PyPI, portanto não foi possível instalar `qiskit`/`qiskit-aer` nele. Para não mascarar essa limitação, o projeto possui dois caminhos:

1. **Qiskit estrito:** `FORZY_QUANTUM_BACKEND=qiskit`, usando `AerSimulator(method='statevector')` + `ZZFeatureMap(4)`;
2. **fallback local identificado:** permite testar toda a integração API/banco/dashboard sem declarar que a execução é Qiskit.

A entrega final deve gerar as métricas quânticas no Mac com o backend estrito ativo. O passo a passo está em `README.md` e `docs/GUIA_EXECUCAO_PASSO_A_PASSO.md`.
