from pathlib import Path
import streamlit as st
import plotly.express as px
from dotenv import load_dotenv

from src.data_prep import prepare_sales_data, load_clean_sales_data
from src.metrics import (
    get_receita_total,
    get_total_pedidos,
    get_ticket_medio,
    get_clientes_unicos,
    get_taxa_cancelamento,
    get_receita_media_por_cliente,
    get_receita_por_mes,
)
from src.llm_tools import ask_data_pilot

load_dotenv()

RAW_PATH = Path("data/sales.csv")
CLEAN_PATH = Path("data/sales_clean.csv")

st.set_page_config(page_title="Data Pilot", layout="wide")
st.title("Data Pilot")

if not RAW_PATH.exists():
    st.error("Arquivo data/sales.csv não encontrado.")
    st.stop()

if not CLEAN_PATH.exists():
    df = prepare_sales_data(str(RAW_PATH), str(CLEAN_PATH))
else:
    df = load_clean_sales_data(str(CLEAN_PATH))

menu = st.sidebar.radio("Menu", ["Painel", "Conversa com os dados"])

if menu == "Painel":
    categories = ["Todas"] + sorted(df["category"].dropna().unique().tolist())
    selected_category = st.selectbox("Filtrar por categoria", categories)

    receita = get_receita_total(df, category=selected_category)
    pedidos = get_total_pedidos(df, category=selected_category)
    ticket = get_ticket_medio(df, category=selected_category)
    clientes = get_clientes_unicos(df, category=selected_category)
    cancel_rate = get_taxa_cancelamento(df, category=selected_category)
    receita_cliente = get_receita_media_por_cliente(df, category=selected_category)

    c1, c2, c3 = st.columns(3)
    c1.metric("Receita Total", f"R$ {receita:,.2f}")
    c2.metric("Pedidos Concluídos", pedidos)
    c3.metric("Ticket Médio", f"R$ {ticket:,.2f}")

    c4, c5, c6 = st.columns(3)
    c4.metric("Clientes Únicos", clientes)
    c5.metric("Taxa de Cancelamento", f"{cancel_rate:.2f}%")
    c6.metric("Receita Média / Cliente", f"R$ {receita_cliente:,.2f}")

    monthly_df = get_receita_por_mes(df, category=selected_category)
    if not monthly_df.empty:
        fig = px.bar(
            monthly_df,
            x="month",
            y="revenue",
            title="Receita Mensal (Pedidos Concluídos)",
            labels={"month": "Mês", "revenue": "Receita (R$)"},
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Sem pedidos concluídos para o filtro selecionado.")

else:
    st.caption("As métricas são calculadas em Python; o modelo apenas escolhe a ferramenta e explica.")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    prompt = st.chat_input("Pergunte sobre vendas, receita, ticket médio ou clientes...")
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Consultando ferramentas..."):
                answer = ask_data_pilot(prompt, df)
            st.markdown(answer)

        st.session_state.messages.append({"role": "assistant", "content": answer})