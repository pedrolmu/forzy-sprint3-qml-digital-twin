import os
import requests
import pandas as pd
import streamlit as st

API_URL = os.getenv("FORZY_API_URL", "http://127.0.0.1:8000")
st.set_page_config(page_title="FORZY Digital Twin", page_icon="⚙️", layout="wide")
st.title("FORZY · Digital Twin Industrial")
st.caption("Sprint 3 — Produto funcional end-to-end | dados reais FORZY + inferência híbrida clássico/QML")


def api_get(path, **params):
    r = requests.get(f"{API_URL}{path}", params=params or None, timeout=20)
    r.raise_for_status(); return r.json()


def api_post(path, payload=None, **params):
    r = requests.post(f"{API_URL}{path}", json=payload, params=params or None, timeout=300)
    r.raise_for_status(); return r.json()

try:
    health = api_get("/health")
    st.success("API conectada", icon="✅")
except Exception:
    st.error("API indisponível. Inicie primeiro: python run_api.py")
    st.stop()

real_tab, lab_tab, gov_tab = st.tabs(["🏭 Digital Twin FORZY real", "🧪 Laboratório híbrido", "🛡️ Governança"])

with real_tab:
    summary = api_get("/forzy/summary")
    st.subheader("Fonte real integrada")
    a,b,c,d = st.columns(4)
    a.metric("Leituras reais", f"{summary['rows']:,}".replace(",", "."))
    a.caption("CSV FORZY fornecido para o Sprint 3")
    b.metric("Início", summary["start"].replace("T", " ")[:19])
    c.metric("Fim", summary["end"].replace("T", " ")[:19])
    d.metric("Dados numéricos ausentes", summary["missing_numeric"])

    series = pd.DataFrame(api_get("/forzy/series", limit=500))
    series["timestamp"] = pd.to_datetime(series["timestamp"])
    st.markdown("#### Histórico dos dois canais")
    st.caption("Velocidade, aceleração e temperatura são exibidas nos valores/unidades exportados pela fonte FORZY; o projeto não inventa unidade ausente no cabeçalho.")
    st.line_chart(series.set_index("timestamp")[["p1_vel", "p2_vel"]])
    st.line_chart(series.set_index("timestamp")[["p1_acc", "p2_acc"]])
    st.line_chart(series.set_index("timestamp")[["p1_temp", "p2_temp"]])

    st.markdown("#### Inspeção e inferência de uma leitura real")
    idx = st.slider("Índice da leitura", 0, summary["rows"] - 1, summary["rows"] - 1)
    source = api_get(f"/forzy/reading/{idx}")
    p1,p2 = st.columns(2)
    with p1:
        st.markdown("**Porta 1**")
        st.metric("Velocidade", source["port1"]["velocidade"])
        st.metric("Aceleração", source["port1"]["aceleracao"])
        st.metric("Temperatura", source["port1"]["temperatura"])
    with p2:
        st.markdown("**Porta 2**")
        st.metric("Velocidade", source["port2"]["velocidade"])
        st.metric("Aceleração", source["port2"]["aceleracao"])
        st.metric("Temperatura", source["port2"]["temperatura"])
    mode = st.selectbox("Motor de inferência", ["compare", "classical", "quantum"], index=0)
    if st.button("Executar inferência sobre leitura real", type="primary"):
        with st.spinner("Executando inferência (QML pode levar alguns segundos na primeira vez)..."):
            out = api_post(f"/forzy/predict/{idx}", mode=mode)
        st.session_state["real_out"] = out
    out = st.session_state.get("real_out")
    if out:
        p = out["primary"]
        x1,x2,x3,x4 = st.columns(4)
        x1.metric("Status", p["status"]); x2.metric("Risco", f"{p['failure_risk']*100:.1f}%")
        x3.metric("Confiança", f"{p['confidence']*100:.1f}%"); x4.metric("Latência", f"{p['latency_ms']:.2f} ms")
        st.warning(out["data_adapter"]["governance_warning"], icon="⚠️")
        st.write(f"**Backend:** {p['backend']}")
        if out.get("note"): st.info(out["note"])
        with st.expander("Rastreabilidade do adaptador de dados"):
            st.json(out["data_adapter"])

with lab_tab:
    st.subheader("Pipeline validado no Sprint 2")
    st.caption("Entrada manual no contrato completo do modelo, útil para demonstrar clássico × QML sem preencher variáveis ausentes no CSV real.")
    with st.sidebar:
        st.header("Laboratório")
        asset = st.text_input("TAG / Asset ID", "MOTOR-001")
        mode_label = st.radio("Modo", ["Clássico", "Quântico", "Comparar"], index=2)
    mode = {"Clássico":"classical", "Quântico":"quantum", "Comparar":"compare"}[mode_label]
    c1,c2,c3,c4,c5 = st.columns(5)
    with c1: temp = st.number_input("Temperatura °C", value=58.0, step=0.5)
    with c2: current = st.number_input("Corrente A", value=11.0, step=0.1)
    with c3: voltage = st.number_input("Tensão V", value=220.0, step=0.5)
    with c4: rpm = st.number_input("RPM", value=1470.0, step=10.0)
    with c5: vibration = st.number_input("Vibração mm/s", value=1.3, step=0.1)
    with st.expander("Sensores complementares"):
        a,b,c,d = st.columns(4)
        with a: pressure = st.number_input("Pressão bar", value=4.5, step=0.1)
        with b: efficiency = st.number_input("Eficiência %", value=91.5, step=0.1)
        with c: thd = st.number_input("THD", value=2.2, step=0.1)
        with d: start_current = st.number_input("Corrente partida A", value=44.2, step=0.5)
    payload = {"asset_id":asset,"tensao_V":voltage,"corrente_A":current,"temperatura_C":temp,"rotacao_RPM":rpm,
               "vibracao_mm_s":vibration,"pressao_bar":pressure,"eficiencia_pct":efficiency,"harmonicos_thd":thd,
               "corrente_partida_A":start_current,"model_mode":mode}
    if st.button("Inferir leitura completa"):
        with st.spinner("Executando inferência..."):
            st.session_state["lab_out"] = api_post("/predict", payload=payload)
    out = st.session_state.get("lab_out")
    if out:
        p = out["primary"]
        m1,m2,m3,m4 = st.columns(4)
        m1.metric("Status", p["status"]); m2.metric("Risco", f"{p['failure_risk']*100:.1f}%")
        m3.metric("Confiança", f"{p['confidence']*100:.1f}%"); m4.metric("Latência", f"{p['latency_ms']:.2f} ms")
        st.write(f"**Manutenção:** {p['maintenance_label']} · **Modelo:** {p['model']} · **Backend:** {p['backend']}")
        if out.get("note"): st.info(out["note"])
        if out.get("classical") and out.get("quantum"):
            c,q = out["classical"], out["quantum"]
            comp = pd.DataFrame([
                {"Motor":"Clássico","Status":c['status'],"Manutenção":c['maintenance_label'],"Risco %":c['failure_risk']*100,"Confiança %":c['confidence']*100,"Latência ms":c['latency_ms'],"Backend":c['backend']},
                {"Motor":"QML","Status":q['status'],"Manutenção":q['maintenance_label'],"Risco %":q['failure_risk']*100,"Confiança %":q['confidence']*100,"Latência ms":q['latency_ms'],"Backend":q['backend']},
            ])
            st.dataframe(comp, use_container_width=True, hide_index=True)
            st.metric("Concordância", "SIM" if out.get("agreement") else "NÃO")

    st.markdown("#### Histórico persistido")
    hist = api_get("/history", limit=100, asset_id=asset)
    if hist:
        dfh = pd.DataFrame(hist)
        cols=[x for x in ["timestamp","status","maintenance_label","failure_risk","confidence","latency_ms","model"] if x in dfh]
        st.dataframe(dfh[cols], use_container_width=True, hide_index=True)
    else:
        st.caption("Sem inferências registradas para este ativo.")

with gov_tab:
    st.subheader("Governança e limites")
    st.markdown("""
- **Procedência:** o CSV real é mantido intacto em `data/forzy_real.csv`; o parser registra apenas uma visão limpa em memória.
- **Rastreabilidade:** cada inferência persistida registra timestamp, ativo, modo, modelo, backend, confiança, risco e latência.
- **Compatibilidade de features:** o CSV real não contém tensão, corrente, RPM, pressão, eficiência, THD ou corrente de partida. Nenhuma dessas grandezas é apresentada como medida real.
- **QML:** quando Qiskit/Aer está instalado, o backend usa `AerSimulator(statevector)` com 4 qubits. Sem Qiskit, o sistema usa fallback local claramente identificado para manter a demonstração funcional.
- **Responsabilidade:** alertas são suporte à decisão; não comandam desligamento automático de equipamento crítico.
- **LGPD:** eventual dado pessoal de operador deve seguir finalidade, minimização, acesso restrito e retenção definida.
""")
