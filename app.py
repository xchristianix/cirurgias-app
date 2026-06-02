import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os

# ─────────────────────────────────────────
# CONFIGURAÇÃO DA PÁGINA
# ─────────────────────────────────────────
st.set_page_config(
    page_title="Cirurgias HC FMUSP",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────
# AUTENTICAÇÃO
# ─────────────────────────────────────────
def check_password():
    if st.session_state.get("authenticated"):
        return True

    st.markdown("""
        <div style='text-align:center; padding:60px 0 20px'>
            <h1 style='color:#1F4E79'>🏥 HC FMUSP</h1>
            <h3 style='color:#555'>Painel de Cirurgias Realizadas</h3>
        </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        pwd = st.text_input("Senha de acesso", type="password")
        if st.button("Entrar", use_container_width=True):
            if pwd == st.secrets["auth"]["password"]:
                st.session_state.authenticated = True
                st.rerun()
            else:
                st.error("Senha incorreta.")
    return False

if not check_password():
    st.stop()

# ─────────────────────────────────────────
# CONSTANTES
# ─────────────────────────────────────────
MESES_PT = {1:"Jan",2:"Fev",3:"Mar",4:"Abr",5:"Mai",6:"Jun",
            7:"Jul",8:"Ago",9:"Set",10:"Out",11:"Nov",12:"Dez"}

CENTROS_OBS = ["CENTRO OBSTETRICO ELETIVO","CENTRO OBSTETRICO EMERGENCIA"]
CC9  = "CENTRO CIRURGICO - 9 PAMB"
CC10 = "CENTRO CIRURGICO - 10 PAMB"
TP_URG = ["EMERGENCIA","URGENCIA"]
TP_ELE = ["ELETIVA","EXTRA","RESERVA"]
SUS_VAL = ["SUS INTERNACAO","SUS AMBULATORIO"]

CORES_CENTRO = {
    "CC - 9° - Urg./Emerg.":  "#C00000",
    "CC - 9° - Eletiva":       "#1F4E79",
    "CO (Centro Obstétrico)":  "#7030A0",
    "CCA (CC - 10 PAMB)":      "#375623",
    "Salas Descentralizadas":  "#BF8F00",
}
COR_AMB = "#375623"
COR_INT = "#833C00"

# ─────────────────────────────────────────
# CARGA DE DADOS
# ─────────────────────────────────────────
@st.cache_data(show_spinner="Carregando dados...")
def load_data():
    path = os.path.join(os.path.dirname(__file__), "data", "cirurgias_consolidado.parquet")
    df = pd.read_parquet(path)
    df["MES_ENTRADA"] = pd.to_datetime(df["MES_ENTRADA"], errors="coerce")
    df["ANO"] = df["ANO"].astype("Int64")
    df["MES"] = df["MES"].astype("Int64")
    df["MES_LABEL"] = df["MES"].map(MESES_PT)
    return df

df_raw = load_data()

# ─────────────────────────────────────────
# CLASSIFICAÇÕES
# ─────────────────────────────────────────
def classify_centro(df):
    def cat(row):
        cc, tp = row["CENTRO_CIRURGICO"], row["TP_CIRURGIA"]
        if cc == CC9 and tp in TP_URG:           return "CC - 9° - Urg./Emerg."
        if cc == CC9 and tp in TP_ELE:           return "CC - 9° - Eletiva"
        if cc in CENTROS_OBS:                    return "CO (Centro Obstétrico)"
        if cc == CC10:                           return "CCA (CC - 10 PAMB)"
        return "Salas Descentralizadas"
    df = df.copy()
    df["CATEGORIA_CENTRO"] = df.apply(cat, axis=1)
    return df

def classify_especialidade(df):
    df = df[df["CONVENIO"].isin(SUS_VAL)].copy()
    amb = df["CENTRO_CIRURGICO"] == CC10
    # Transplante de fígado: inclui urgência/emergência pois todos os transplantes são assim
    transplante_figado = (
        (df["CENTRO_CIRURGICO"] == CC9) &
        (df["GRUPO_CIRURGIA"] == "TRANSPLANTE ORGAOS DO AP DIGESTIVO (1CH)")
    )
    int_ = (
        ((df["CENTRO_CIRURGICO"] == CC9) & (df["TP_CIRURGIA"].isin(TP_ELE))) |
        (df["CENTRO_CIRURGICO"].isin(CENTROS_OBS)) |
        transplante_figado
    )
    df = df[amb | int_].copy()
    df["TIPO"] = df.apply(lambda r: "Ambulatorial" if r["CENTRO_CIRURGICO"] == CC10 else "Internado", axis=1)

    def esp_label(row):
        cc  = row["CENTRO_CIRURGICO"]
        esp = str(row.get("ESPECIALIDADE",""))
        grp = str(row.get("GRUPO_CIRURGIA",""))
        if cc in CENTROS_OBS:                                         return "Obstetrícia"
        if esp == "GINECOLOGIA E OBSTETRICIA":                        return "Ginecologia"
        if esp == "CIR DO APARELHO DIGESTIVO":
            return "Transplante Ap. Digestivo" if "TRANSPLANTE ORGAOS DO AP DIGESTIVO" in grp else "Cir. Aparelho Digestivo"
        if esp == "UROLOGIA":
            return "Transplante Renal/Rim" if any(x in grp.upper() for x in ["RENAL","RIM"]) else "Urologia"
        MAP = {
            "ANESTESIOLOGIA":"Anestesiologia","CIR DE CABECA E PESCOCO":"Cir. Cabeça e Pescoço",
            "CIR GERAL":"Cir. Geral","CIR PEDIATRICA":"Cir. Pediátrica","CIR PLASTICA":"Cir. Plástica",
            "CIR TORACICA":"Cir. Torácica","CIR VASCULAR":"Cir. Vascular","DERMATOLOGIA":"Dermatologia",
            "HEMATOLOGIA E HEMOTERAPIA":"Hematologia e Hemoterapia","NEUROCIRURGIA":"Neurocirurgia",
            "ODONTOLOGIA":"Odontologia","OFTALMOLOGIA":"Oftalmologia",
            "ORTOPEDIA E TRAUMATOLOGIA":"Ortopedia e Traumatologia",
            "OTORRINOLARINGOLOGIA":"Otorrinolaringologia",
        }
        return MAP.get(esp, esp if esp else "Outras")

    df["ESPECIALIDADE_LABEL"] = df.apply(esp_label, axis=1)
    return df

# ─────────────────────────────────────────
# SIDEBAR — FILTROS
# ─────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🏥 HC FMUSP\n**Painel de Cirurgias**")
    st.divider()

    anos = sorted(df_raw["ANO"].dropna().unique().astype(int))
    ano_min, ano_max = min(anos), max(anos)

    st.markdown("### 📅 Período")
    ano_sel = st.slider("Ano", ano_min, ano_max, (ano_min, ano_max))

    meses_lista = list(MESES_PT.values())
    mes_ini_lbl = st.selectbox("Mês inicial", meses_lista, index=0)
    mes_fim_lbl = st.selectbox("Mês final",   meses_lista, index=11)
    mes_ini_n = [k for k,v in MESES_PT.items() if v == mes_ini_lbl][0]
    mes_fim_n = [k for k,v in MESES_PT.items() if v == mes_fim_lbl][0]

    st.divider()

    # Filtro de especialidade — preenchido depois de classificar
    st.markdown("### 🔬 Especialidade (SUS)")
    # Lista fixa de todas as especialidades possíveis
    TODAS_ESP = [
        "Anestesiologia", "Cir. Aparelho Digestivo", "Transplante Ap. Digestivo",
        "Cir. Cabeça e Pescoço", "Cir. Geral", "Cir. Pediátrica", "Cir. Plástica",
        "Cir. Torácica", "Cir. Vascular", "Dermatologia", "Ginecologia",
        "Hematologia e Hemoterapia", "Neurocirurgia", "Obstetrícia", "Odontologia",
        "Oftalmologia", "Ortopedia e Traumatologia", "Otorrinolaringologia",
        "Urologia", "Transplante Renal/Rim",
    ]
    esp_sel = st.multiselect(
        "Selecione (vazio = todas)",
        options=TODAS_ESP,
        default=[],
        placeholder="Todas as especialidades",
    )

    st.divider()
    st.caption(f"📊 {len(df_raw):,} registros únicos (2015–2026)")
    if st.button("🚪 Sair"):
        st.session_state.authenticated = False
        st.rerun()

# ─────────────────────────────────────────
# FILTRO PERÍODO
# ─────────────────────────────────────────
df = df_raw[
    (df_raw["ANO"] >= ano_sel[0]) & (df_raw["ANO"] <= ano_sel[1]) &
    (df_raw["MES"] >= mes_ini_n)  & (df_raw["MES"] <= mes_fim_n)
].copy()

# ─────────────────────────────────────────
# CLASSIFICAR (antes do header para os KPIs ficarem corretos)
# ─────────────────────────────────────────
df_centro = classify_centro(df)
df_esp    = classify_especialidade(df)

# Aplicar filtro de especialidade
if esp_sel:
    df_esp_filtrado = df_esp[df_esp["ESPECIALIDADE_LABEL"].isin(esp_sel)]
else:
    df_esp_filtrado = df_esp

# KPIs — "Total de Cirurgias" também reflete o filtro de especialidade quando ativo
total_geral = len(df_esp_filtrado) if esp_sel else len(df)
total_sus   = len(df_esp_filtrado)
total_amb   = int((df_esp_filtrado["TIPO"] == "Ambulatorial").sum())
total_int   = int((df_esp_filtrado["TIPO"] == "Internado").sum())
label_total = "Total (especialidade sel.)" if esp_sel else "Total de Cirurgias"

# ─────────────────────────────────────────
# HEADER
# ─────────────────────────────────────────
logo_path = os.path.join(os.path.dirname(__file__), "logo_ichc.png")
col_logo, col_titulo = st.columns([1, 6])
with col_logo:
    if os.path.exists(logo_path):
        st.image(logo_path, width=180)
with col_titulo:
    st.markdown(f"""
        <h1 style='color:#1F4E79;margin-bottom:0;padding-top:10px'>
            Cirurgias Realizadas — Instituto Central
        </h1>
        <p style='color:#666;margin-top:4px'>
            ICHC · Hospital das Clínicas FMUSP · Avisos cirúrgicos únicos ·
            Período: {mes_ini_lbl}/{ano_sel[0]} a {mes_fim_lbl}/{ano_sel[1]}
        </p>
    """, unsafe_allow_html=True)
st.divider()

# ─────────────────────────────────────────
# KPIs
# ─────────────────────────────────────────
k1, k2, k3, k4 = st.columns(4)
for col, label, val, cor in [
    (k1, label_total,          total_geral, "#1F4E79"),
    (k2, "Total SUS",           total_sus,   "#375623"),
    (k3, "Ambulatorial (SUS)",  total_amb,   "#375623"),
    (k4, "Internado (SUS)",     total_int,   "#833C00"),
]:
    col.markdown(f"""
        <div style='background:#fff;border-left:5px solid {cor};border-radius:8px;
                    padding:16px 20px;box-shadow:0 1px 4px rgba(0,0,0,.08)'>
            <div style='color:#888;font-size:13px'>{label}</div>
            <div style='color:{cor};font-size:32px;font-weight:700'>{val:,}</div>
        </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ─────────────────────────────────────────
# ABAS
# ─────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["📊 Por Centro Cirúrgico","🔬 Por Especialidade","📈 Evolução Histórica"])

# ══ ABA 1 ══
with tab1:
    st.markdown("### Cirurgias por Centro Cirúrgico")
    st.caption("Todos os convênios · Avisos únicos · ICHC")

    resumo = (df_centro.groupby("CATEGORIA_CENTRO").size()
              .reset_index(name="N").sort_values("N", ascending=False))
    resumo["Pct"] = (resumo["N"] / resumo["N"].sum() * 100).round(1)

    col_g, col_t = st.columns([3,2])
    with col_g:
        fig = px.bar(resumo, x="CATEGORIA_CENTRO", y="N", color="CATEGORIA_CENTRO",
                     color_discrete_map=CORES_CENTRO, text="N",
                     labels={"CATEGORIA_CENTRO":"","N":"N° Cirurgias"})
        fig.update_traces(textposition="outside", textfont_size=13)
        fig.update_layout(showlegend=False, plot_bgcolor="white",
                          yaxis=dict(gridcolor="#eee"), margin=dict(t=20,b=10), height=380)
        st.plotly_chart(fig, use_container_width=True)
    with col_t:
        st.dataframe(resumo.rename(columns={"CATEGORIA_CENTRO":"Centro","N":"N° Cirurgias","Pct":"%"}),
                     use_container_width=True, hide_index=True)

    st.markdown("#### Evolução Mensal por Centro")
    mensal = (df_centro.groupby(["ANO","MES","MES_LABEL","CATEGORIA_CENTRO"])
              .size().reset_index(name="N").sort_values(["ANO","MES"]))
    mensal["PERIODO"] = mensal["ANO"].astype(str) + "/" + mensal["MES_LABEL"]
    fig2 = px.line(mensal, x="PERIODO", y="N", color="CATEGORIA_CENTRO",
                   color_discrete_map=CORES_CENTRO, markers=True,
                   labels={"PERIODO":"Período","N":"N° Cirurgias","CATEGORIA_CENTRO":"Centro"})
    fig2.update_layout(plot_bgcolor="white", height=360,
                       yaxis=dict(gridcolor="#eee"), xaxis=dict(tickangle=-45),
                       margin=dict(t=20,b=60))
    st.plotly_chart(fig2, use_container_width=True)

# ══ ABA 2 ══
with tab2:
    st.markdown("### Cirurgias por Especialidade — SUS")
    st.caption("SUS · Ambulatorial = CC 10 PAMB · Internado = CC 9 PAMB (Elet/Extra/Res) + CO")

    if esp_sel:
        st.info(f"🔍 Filtrando: {', '.join(esp_sel)}")

    esp_piv = (df_esp_filtrado.groupby(["ESPECIALIDADE_LABEL","TIPO"]).size()
               .reset_index(name="N")
               .pivot(index="ESPECIALIDADE_LABEL", columns="TIPO", values="N")
               .fillna(0).astype(int).reset_index())
    for c in ["Ambulatorial","Internado"]:
        if c not in esp_piv.columns: esp_piv[c] = 0
    esp_piv["Total"] = esp_piv["Ambulatorial"] + esp_piv["Internado"]
    esp_piv = esp_piv.sort_values("Total", ascending=False)

    col_g2, col_t2 = st.columns([3,2])
    with col_g2:
        fig3 = go.Figure()
        fig3.add_trace(go.Bar(name="Ambulatorial", x=esp_piv["ESPECIALIDADE_LABEL"],
                              y=esp_piv["Ambulatorial"], marker_color=COR_AMB))
        fig3.add_trace(go.Bar(name="Internado", x=esp_piv["ESPECIALIDADE_LABEL"],
                              y=esp_piv["Internado"], marker_color=COR_INT))
        fig3.update_layout(barmode="stack", plot_bgcolor="white", height=420,
                           yaxis=dict(gridcolor="#eee"), xaxis=dict(tickangle=-45),
                           margin=dict(t=20,b=120),
                           legend=dict(orientation="h",yanchor="bottom",y=1.02))
        st.plotly_chart(fig3, use_container_width=True)
    with col_t2:
        st.dataframe(esp_piv.rename(columns={"ESPECIALIDADE_LABEL":"Especialidade"}),
                     use_container_width=True, hide_index=True)

    st.markdown("#### Distribuição Ambulatorial × Internado — Top 10 especialidades")
    col_d1, col_d2 = st.columns(2)
    for col_d, tipo, cor in [(col_d1,"Ambulatorial",COR_AMB),(col_d2,"Internado",COR_INT)]:
        sub = df_esp_filtrado[df_esp_filtrado["TIPO"]==tipo].groupby("ESPECIALIDADE_LABEL").size().reset_index(name="N")
        sub = sub.sort_values("N",ascending=False).head(10)
        fig_d = px.pie(sub, names="ESPECIALIDADE_LABEL", values="N",
                       title=f"{tipo} — Top 10", hole=0.45,
                       color_discrete_sequence=px.colors.sequential.Blues_r)
        fig_d.update_layout(margin=dict(t=40,b=10), height=340)
        col_d.plotly_chart(fig_d, use_container_width=True)

# ══ ABA 3 ══
with tab3:
    st.markdown("### Evolução Histórica")

    mensal_hist = (df_centro.groupby(["ANO","MES","MES_LABEL"]).size()
                   .reset_index(name="N").sort_values(["ANO","MES"]))
    mensal_hist["PERIODO"] = mensal_hist["ANO"].astype(str)+"/"+mensal_hist["MES_LABEL"]

    fig_h = px.area(mensal_hist, x="PERIODO", y="N",
                    labels={"PERIODO":"Período","N":"N° Cirurgias"},
                    color_discrete_sequence=["#1F4E79"])
    fig_h.update_layout(plot_bgcolor="white", height=340,
                        yaxis=dict(gridcolor="#eee"), xaxis=dict(tickangle=-45),
                        margin=dict(t=20,b=80))
    st.plotly_chart(fig_h, use_container_width=True)

    st.markdown("#### Total Anual")
    anual = df_centro.groupby("ANO").size().reset_index(name="N").sort_values("ANO")
    anual["Variação"] = anual["N"].pct_change().mul(100).round(1)
    anual["Variação"] = anual["Variação"].apply(
        lambda x: f"+{x:.1f}%" if pd.notna(x) and x>0 else (f"{x:.1f}%" if pd.notna(x) else "—"))

    col_a, col_b = st.columns([2,1])
    with col_a:
        fig_a = px.bar(anual, x="ANO", y="N", text="N",
                       color_discrete_sequence=["#1F4E79"],
                       labels={"ANO":"Ano","N":"N° Cirurgias"})
        fig_a.update_traces(textposition="outside", textfont_size=12)
        fig_a.update_layout(plot_bgcolor="white", height=320,
                            yaxis=dict(gridcolor="#eee"), margin=dict(t=30,b=10))
        st.plotly_chart(fig_a, use_container_width=True)
    with col_b:
        st.dataframe(anual.rename(columns={"ANO":"Ano","N":"Total"}),
                     use_container_width=True, hide_index=True)

    st.markdown("#### Por Centro — Visão Anual")
    anual_cc = (df_centro.groupby(["ANO","CATEGORIA_CENTRO"]).size()
                .reset_index(name="N").sort_values(["ANO","N"],ascending=[True,False]))
    fig_ac = px.bar(anual_cc, x="ANO", y="N", color="CATEGORIA_CENTRO",
                    color_discrete_map=CORES_CENTRO, barmode="stack",
                    labels={"ANO":"Ano","N":"N° Cirurgias","CATEGORIA_CENTRO":"Centro"})
    fig_ac.update_layout(plot_bgcolor="white", height=360,
                         yaxis=dict(gridcolor="#eee"), margin=dict(t=20,b=20),
                         legend=dict(orientation="h",yanchor="bottom",y=1.02))
    st.plotly_chart(fig_ac, use_container_width=True)

# ─────────────────────────────────────────
# RODAPÉ
# ─────────────────────────────────────────
st.divider()
st.markdown("""
    <div style='text-align:center; color:#999; font-size:13px; padding:8px 0 16px 0'>
        Desenvolvido pelo setor de <strong>Informações Gerenciais — ICHC FMUSP</strong><br>
        Dúvidas? Ramal <strong>7837</strong>
    </div>
""", unsafe_allow_html=True)
