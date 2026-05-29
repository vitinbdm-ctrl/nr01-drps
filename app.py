"""
NR-01 DRPS — Diagnóstico de Riscos Psicossociais
Aplicação Streamlit local — v1.0

Uso:
    streamlit run app.py
"""

import io
from datetime import date

import numpy as np
import pandas as pd
import streamlit as st

from logic import (
    TOPIC_MAP, TOPICS, PROB_LABELS,
    load_forms_data, compute_corrected, topic_summary, apply_risk_matrix,
    classify_gravity, RISK_COLORS, GRAV_COLORS,
)
from charts import (
    chart_risk_matrix, chart_gravity_by_sector,
    chart_general_gravity, chart_risk_distribution, chart_sector_comparison,
)
from pdf_export import generate_pdf

# ── Configuração da página ──────────────────────────────────────────────────
st.set_page_config(
    page_title="NR-01 DRPS",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS customizado ─────────────────────────────────────────────────────────
st.markdown("""
<style>
    [data-testid="stSidebar"] { background-color: #1a3a5c; color: white; }
    [data-testid="stSidebar"] * { color: white !important; }
    [data-testid="stSidebar"] .stSelectbox label { color: white !important; }
    .main-header {
        background: linear-gradient(135deg, #1a3a5c 0%, #2980b9 100%);
        padding: 1.5rem 2rem; border-radius: 10px; margin-bottom: 1.5rem;
        color: white;
    }
    .metric-card {
        background: white; border-radius: 8px; padding: 1rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08); text-align: center;
        border-left: 4px solid #1a3a5c;
    }
    .risk-baixo   { background: #eafaf1; border-left-color: #2ecc71; }
    .risk-medio   { background: #fefce8; border-left-color: #f1c40f; }
    .risk-alto    { background: #fef9ef; border-left-color: #e67e22; }
    .risk-critico { background: #fdedec; border-left-color: #e74c3c; }
    .section-title { font-size: 1.1rem; font-weight: 700; color: #1a3a5c;
                     border-bottom: 2px solid #2980b9; padding-bottom: 4px; margin: 1rem 0 0.5rem; }
    .badge {
        display: inline-block; padding: 3px 10px; border-radius: 12px;
        font-size: 0.8rem; font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

BADGE_COLORS = {
    "Baixo":   ("#2ecc71", "#1a5c36"),
    "Médio":   ("#f1c40f", "#7d6608"),
    "Alto":    ("#e67e22", "#7d3c07"),
    "Crítico": ("#e74c3c", "#7b241c"),
    "Baixa":   ("#2ecc71", "#1a5c36"),
    "Média":   ("#f1c40f", "#7d6608"),
    "Alta":    ("#e74c3c", "#7b241c"),
}

def badge(text):
    bg, fg = BADGE_COLORS.get(text, ("#95a5a6", "#2c3e50"))
    return f'<span class="badge" style="background:{bg};color:{fg};">{text}</span>'


# ═══════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ═══════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## 🧠 NR-01 DRPS")
    st.markdown("**Diagnóstico de Riscos Psicossociais**")
    st.markdown("---")

    st.markdown("### 📂 Arquivo de Dados")
    uploaded = st.file_uploader(
        "Upload do arquivo (Excel ou CSV)",
        type=["xlsx", "xls", "csv"],
        help="Arquivo exportado do Microsoft Forms com as respostas do questionário."
    )

    st.markdown("---")
    st.markdown("### 🏷️ Identificação")
    psychologist = st.text_input("Nome do Psicólogo(a)", value="")
    crp          = st.text_input("CRP", value="")
    cnpj         = st.text_input("CNPJ da Empresa", value="")
    elab_date    = st.date_input("Data de Elaboração", value=date.today())

    st.markdown("---")
    st.markdown("### ℹ️ Sobre")
    st.caption("Sistema automatizado de diagnóstico conforme NR-01 (Portaria MTE 1.419/2024).")


# ═══════════════════════════════════════════════════════════════════════════
# CABEÇALHO PRINCIPAL
# ═══════════════════════════════════════════════════════════════════════════
st.markdown("""
<div class="main-header">
    <h1 style="margin:0; font-size:1.8rem;">🧠 DRPS — Diagnóstico de Riscos Psicossociais</h1>
    <p style="margin:0.3rem 0 0; opacity:0.85;">NR-01 | Portaria MTE 1.419/2024 | Sistema Automatizado de Análise</p>
</div>
""", unsafe_allow_html=True)

if not uploaded:
    st.info("👈 **Faça o upload do arquivo de dados** na barra lateral para iniciar o diagnóstico.")
    st.markdown("""
    ### Como usar este sistema

    1. **Upload do arquivo** — Exporte o formulário do Microsoft Forms em Excel (.xlsx) e faça o upload
    2. **Selecione o setor** — Escolha o setor a analisar (ou veja os dados gerais)
    3. **Defina a Probabilidade** — Para cada tópico, selecione a probabilidade (avaliação qualitativa do psicólogo)
    4. **Visualize os resultados** — Gráficos e tabelas são gerados automaticamente
    5. **Exporte o PDF** — Gere o relatório profissional do setor selecionado

    ---
    ### Estrutura esperada do arquivo

    O arquivo deve ter **cabeçalho na linha 4** (padrão do modelo NR-01) com as colunas:
    - **Carimbo de data/hora** | **Cargo** | **Setor** | **Q01 a Q50** (perguntas numeradas)

    A escala do Forms deve ser **0 a 4**, convertida automaticamente para a escala 1-3 da NR-01.
    """)
    st.stop()


# ═══════════════════════════════════════════════════════════════════════════
# CARREGAMENTO DE DADOS
# ═══════════════════════════════════════════════════════════════════════════
@st.cache_data(show_spinner="Processando dados...")
def load_and_process(file_bytes, file_name):
    file_obj = io.BytesIO(file_bytes)
    file_obj.name = file_name
    df = load_forms_data(file_obj)
    corrected = compute_corrected(df)
    return df, corrected

try:
    raw_bytes  = uploaded.read()
    df, corrected = load_and_process(raw_bytes, uploaded.name)
except Exception as e:
    st.error(f"❌ Erro ao processar o arquivo: {e}")
    st.stop()

sectors      = sorted(df["Setor"].unique().tolist())
sector_opts  = ["Todos"] + sectors

st.success(f"✅ Arquivo carregado: **{len(df)} respondentes** | **{len(sectors)} setores** detectados")


# ═══════════════════════════════════════════════════════════════════════════
# TABS PRINCIPAIS
# ═══════════════════════════════════════════════════════════════════════════
tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Análise por Setor",
    "🏢 Visão Geral da Empresa",
    "📐 Probabilidade & Risco",
    "📄 Relatório & PDF",
])


# ───────────────────────────────────────────────────────────────────────────
# TAB 1 — ANÁLISE POR SETOR
# ───────────────────────────────────────────────────────────────────────────
with tab1:
    col_sel, col_n = st.columns([3, 1])
    with col_sel:
        sector_choice = st.selectbox("**Selecionar Setor**", sector_opts, key="sector_tab1")
    with col_n:
        n_resp = len(df) if sector_choice == "Todos" else len(df[df["Setor"] == sector_choice])
        st.metric("Respondentes", n_resp)

    summary = topic_summary(corrected, sector_choice)

    # KPIs
    st.markdown('<p class="section-title">Resumo de Gravidade</p>', unsafe_allow_html=True)
    counts   = summary["Classificação Gravidade"].value_counts()
    k1, k2, k3 = st.columns(3)
    k1.metric("🟢 Baixa Gravidade", f"{counts.get('Baixa', 0)} tópicos")
    k2.metric("🟡 Média Gravidade",  f"{counts.get('Média', 0)} tópicos")
    k3.metric("🔴 Alta Gravidade",   f"{counts.get('Alta', 0)} tópicos")

    # Tabela
    st.markdown('<p class="section-title">Detalhamento por Tópico</p>', unsafe_allow_html=True)
    def style_row(row):
        grav  = row["Classificação Gravidade"]
        color = {"Baixa": "#eafaf1", "Média": "#fefce8", "Alta": "#fdedec"}.get(grav, "")
        return [f"background-color: {color}"] * len(row)

    styled = summary.style.apply(style_row, axis=1).format({"Média Gravidade": "{:.2f}"})
    st.dataframe(styled, use_container_width=True, height=500)

    # Gráfico
    st.markdown('<p class="section-title">Gráfico de Gravidade</p>', unsafe_allow_html=True)
    # Placeholder — sem probabilidade ainda; usaremos gravidade + risco neutro
    placeholder_prob = {t: 1 for t in TOPICS}
    result_placeholder = apply_risk_matrix(summary, placeholder_prob)
    chart_bytes = chart_risk_matrix(result_placeholder, f"Gravidade por Tópico — {sector_choice}")
    st.image(chart_bytes, use_container_width=True)


# ───────────────────────────────────────────────────────────────────────────
# TAB 2 — VISÃO GERAL
# ───────────────────────────────────────────────────────────────────────────
with tab2:
    st.markdown('<p class="section-title">Comparação de Gravidade entre Setores</p>', unsafe_allow_html=True)
    st.image(chart_sector_comparison(corrected, TOPIC_MAP), use_container_width=True)

    st.markdown('<p class="section-title">Heatmap: Gravidade por Setor × Tópico</p>', unsafe_allow_html=True)
    st.image(chart_gravity_by_sector(corrected, TOPIC_MAP), use_container_width=True)

    st.markdown('<p class="section-title">Radar — Gravidade Geral da Empresa</p>', unsafe_allow_html=True)
    st.image(chart_general_gravity(corrected, TOPIC_MAP), use_container_width=True)


# ───────────────────────────────────────────────────────────────────────────
# TAB 3 — PROBABILIDADE & RISCO
# ───────────────────────────────────────────────────────────────────────────
with tab3:
    st.info("""
    **Instrução:** Selecione o setor e defina a **Probabilidade** para cada tópico com base
    na avaliação qualitativa do psicólogo (entrevistas, observações, histórico).
    A Matriz de Risco NR-01 será calculada automaticamente.
    """)

    col_s, col_h = st.columns([3, 1])
    with col_s:
        sector_prob = st.selectbox("**Setor para avaliação de probabilidade**", sectors, key="sector_prob")

    summary_prob = topic_summary(corrected, sector_prob)

    st.markdown(f'<p class="section-title">Definição de Probabilidade — {sector_prob}</p>',
                unsafe_allow_html=True)

    prob_cols    = st.columns(2)
    probabilities = {}

    for i, topic in enumerate(TOPICS):
        row = summary_prob[summary_prob["Tópico"] == topic].iloc[0]
        mean_g = row["Média Gravidade"]
        class_g = row["Classificação Gravidade"]

        with prob_cols[i % 2]:
            with st.container():
                st.markdown(f"**{topic}**")
                c1, c2 = st.columns([2, 1])
                with c1:
                    prob_val = st.selectbox(
                        "Probabilidade",
                        options=[1, 2, 3],
                        format_func=lambda x: f"{x} — {PROB_LABELS[x]}",
                        key=f"prob_{sector_prob}_{topic}",
                        label_visibility="collapsed",
                    )
                with c2:
                    st.markdown(
                        f"Grav: {badge(class_g)} ({mean_g:.2f})",
                        unsafe_allow_html=True
                    )
                probabilities[topic] = prob_val
                st.markdown("---")

    # Calcular matriz
    result = apply_risk_matrix(summary_prob, probabilities)

    st.markdown('<p class="section-title">Resultado da Matriz de Risco</p>', unsafe_allow_html=True)

    # Métricas de risco
    risk_counts = result["Nível de Risco"].value_counts()
    rc1, rc2, rc3, rc4 = st.columns(4)
    rc1.metric("🟢 Baixo",   risk_counts.get("Baixo", 0))
    rc2.metric("🟡 Médio",   risk_counts.get("Médio", 0))
    rc3.metric("🟠 Alto",    risk_counts.get("Alto", 0))
    rc4.metric("🔴 Crítico", risk_counts.get("Crítico", 0))

    # Tabela de resultado
    display_result = result[["Tópico", "Média Gravidade", "Classificação Gravidade",
                               "Prob. Label", "Nível de Risco"]].copy()
    display_result.columns = ["Tópico", "Méd. Gravidade", "Gravidade", "Probabilidade", "Risco"]

    def style_risk(row):
        risk = row["Risco"]
        bg   = {"Baixo": "#eafaf1", "Médio": "#fefce8", "Alto": "#fef9ef", "Crítico": "#fdedec"}.get(risk, "")
        return [f"background-color: {bg}"] * len(row)

    st.dataframe(
        display_result.style.apply(style_risk, axis=1).format({"Méd. Gravidade": "{:.2f}"}),
        use_container_width=True,
        height=500,
    )

    # Gráficos
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        st.image(chart_risk_matrix(result, f"Matriz de Risco — {sector_prob}"),
                 use_container_width=True)
    with col_g2:
        st.image(chart_risk_distribution(result, sector_prob),
                 use_container_width=True)

    # Armazena resultado na sessão para uso no PDF
    st.session_state["result_df"]      = result
    st.session_state["sector_label"]   = sector_prob
    st.session_state["probabilities"]  = probabilities


# ───────────────────────────────────────────────────────────────────────────
# TAB 4 — RELATÓRIO & PDF
# ───────────────────────────────────────────────────────────────────────────
with tab4:
    st.markdown("""
    Configure a identificação na **barra lateral** (nome do psicólogo, CRP, CNPJ, data)
    e defina as probabilidades na aba **Probabilidade & Risco** antes de gerar o relatório.
    """)

    if "result_df" not in st.session_state:
        st.warning("⚠️ Defina as probabilidades na aba **Probabilidade & Risco** primeiro.")
    else:
        result      = st.session_state["result_df"]
        sec_label   = st.session_state["sector_label"]

        st.markdown(f"**Setor selecionado:** {sec_label}")
        st.markdown(f"**Psicólogo(a):** {psychologist or '(não informado)'} | **CRP:** {crp or '(não informado)'}")

        if st.button("🔄 Gerar Prévia dos Gráficos para PDF", use_container_width=True):
            with st.spinner("Gerando gráficos..."):
                r_bytes = chart_risk_matrix(result, f"Matriz de Risco — {sec_label}")
                d_bytes = chart_risk_distribution(result, sec_label)
                radar_b = chart_general_gravity(corrected, TOPIC_MAP)
            st.image(r_bytes, caption="Gráfico 1 — Matriz de Risco", use_container_width=True)
            c1, c2 = st.columns(2)
            with c1: st.image(d_bytes, caption="Gráfico 2 — Distribuição do Risco")
            with c2: st.image(radar_b, caption="Gráfico 3 — Radar Geral")

        st.markdown("---")
        if st.button("📄 Exportar Relatório em PDF", type="primary", use_container_width=True):
            if not psychologist:
                st.error("Preencha o nome do Psicólogo(a) na barra lateral.")
            else:
                with st.spinner("Gerando PDF profissional..."):
                    r_bytes = chart_risk_matrix(result, f"Matriz de Risco — {sec_label}")
                    d_bytes = chart_risk_distribution(result, sec_label)
                    radar_b = chart_general_gravity(corrected, TOPIC_MAP)

                    pdf_bytes = generate_pdf(
                        result_df        = result,
                        sector_label     = sec_label,
                        psychologist     = psychologist,
                        crp              = crp,
                        cnpj             = cnpj,
                        elaboration_date = elab_date,
                        chart_risk_bytes = r_bytes,
                        chart_dist_bytes = d_bytes,
                        chart_radar_bytes= radar_b,
                    )

                filename = f"DRPS_NR01_{sec_label}_{elab_date}.pdf".replace(" ", "_")
                st.download_button(
                    label    = f"⬇️ Baixar PDF — {filename}",
                    data     = pdf_bytes,
                    file_name= filename,
                    mime     = "application/pdf",
                    use_container_width=True,
                )
                st.success("✅ PDF gerado com sucesso!")

        # Exportar tabela Excel
        st.markdown("---")
        st.markdown("### 📊 Exportar Tabela de Resultados (Excel)")
        if st.button("📊 Gerar Excel", use_container_width=True):
            buf = io.BytesIO()
            with pd.ExcelWriter(buf, engine="openpyxl") as writer:
                result.to_excel(writer, sheet_name="Análise de Risco", index=False)
                topic_summary(corrected, "Todos").to_excel(
                    writer, sheet_name="Resumo Geral", index=False)
                for sec in sectors:
                    ts = topic_summary(corrected, sec)
                    ts.to_excel(writer, sheet_name=sec[:30], index=False)
            buf.seek(0)
            fname = f"DRPS_NR01_{elab_date}.xlsx"
            st.download_button(
                label    = f"⬇️ Baixar Excel — {fname}",
                data     = buf.read(),
                file_name= fname,
                mime     = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
