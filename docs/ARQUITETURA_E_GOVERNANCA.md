# Arquitetura, Governança e Roadmap

## Arquitetura end-to-end

O produto separa claramente a camada de **dados reais FORZY** da camada de **features legadas do Sprint 2**. Essa separação evita data leakage conceitual e deixa a procedência explícita.

Fluxo: `CSV/IoT -> Parser -> Adaptador governado -> Feature engineering -> MinMax -> PCA(4) -> Hybrid Engine -> FastAPI -> SQLite -> Streamlit`.

O motor híbrido suporta três modos: clássico, quântico e comparação. Em `compare`, o resultado clássico é primário por menor custo operacional; QML funciona como segunda opinião experimental.

## Dados reais FORZY

O arquivo contém duas portas com velocidade, aceleração e temperatura. Como não existem todas as features do treinamento anterior, o adaptador usa apenas temperatura medida e uma proxy de vibração baseada na velocidade da fonte. Os demais campos são referências nominais do Sprint 2 e são identificados como tal.

## QML

O caminho estrito utiliza 4 qubits, `ZZFeatureMap` e estado final calculado no `AerSimulator(method='statevector')`. O kernel de fidelidade é `|<psi(x)|psi(y)>|²` e alimenta SVC com kernel pré-computado. Isso mantém a lógica de quantum kernel usada no Sprint 2 e torna o uso do Aer explícito e auditável.

## Governança

1. procedência e versionamento dos datasets;
2. validação de schema e faixa na API;
3. rastreabilidade de transformações;
4. registro de modelo, backend, latência e confiança;
5. nenhuma decisão crítica automatizada sem validação humana;
6. LGPD aplicada caso dados de operador sejam associados ao ativo;
7. separação entre medição real, proxy e valor nominal.

## Roadmap

1. simulador ideal Aer/statevector e benchmark;
2. modelo de ruído NISQ e mitigação;
3. execução controlada em hardware real;
4. arquitetura cloud híbrida/assíncrona;
5. produção somente diante de ganho mensurável frente a custo, ruído, latência e complexidade.
