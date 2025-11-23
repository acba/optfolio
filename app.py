import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from datetime import datetime, timedelta

# Importa módulos locais
from modules import data_loader, optimizer, visualizer

# Configuração da Página
st.set_page_config(page_title="Otimizador de Carteira Markowitz", layout="wide")

st.title("📈 Otimizador de Portfólio Inteligente")
st.markdown("""
Esta ferramenta permite selecionar ativos (Ações BR, Stocks, FIIs, Cripto, etc.),
definir restrições de alocação e encontrar a carteira ideal usando a Teoria de Markowitz.
""")

# --- Sidebar: Configurações Globais ---
with st.sidebar:
    st.header("Configurações")
    end_date = datetime.today()
    start_date = st.date_input("Data de Início", value=end_date - timedelta(days=365*2))

    st.info("Dica: Para Tesouro Direto, use ETFs como proxy se possível (ex: IMAB11, IRFM11) ou tickers específicos se disponíveis no Yahoo Finance.")

# --- Passo 1: Entrada de Dados (Tabela Interativa) ---
st.subheader("1. Seleção de Ativos e Restrições")

if 'portfolio_data' not in st.session_state:
    # Dados iniciais de exemplo
    default_data = [
        {"Ativo": "PETR4.SA", "Min %": 0.0, "Max %": 1.0},
        {"Ativo": "VALE3.SA", "Min %": 0.0, "Max %": 0.5},
        {"Ativo": "IVVB11.SA", "Min %": 0.1, "Max %": 1.0}, # S&P 500
        {"Ativo": "BTC-USD", "Min %": 0.0, "Max %": 0.1},
        {"Ativo": "HGLG11.SA", "Min %": 0.0, "Max %": 1.0}  # FII
    ]
    st.session_state.portfolio_data = pd.DataFrame(default_data)

# Tabela Editável
column_config = {
    "Min %": st.column_config.NumberColumn(min_value=0, max_value=1, format="%.2f"),
    "Max %": st.column_config.NumberColumn(min_value=0, max_value=1, format="%.2f"),
    "Ativo": st.column_config.TextColumn(help="Código Yahoo Finance (ex: PETR4.SA, AAPL)")
}

edited_df = st.data_editor(
    st.session_state.portfolio_data,
    num_rows="dynamic",
    column_config=column_config,
    use_container_width=True
)

# Botão para processar
if st.button("Baixar Dados e Calcular"):
    tickers = edited_df["Ativo"].dropna().unique().tolist()

    if not tickers:
        st.warning("Adicione pelo menos um ativo.")
        st.stop()

    with st.spinner('Baixando dados de mercado...'):
        prices_df = data_loader.get_market_data(tickers, start_date, end_date)

    if prices_df.empty:
        st.error("Não foi possível obter dados. Verifique os códigos dos ativos.")
    else:
        # Salva no estado para não perder ao interagir com widgets
        st.session_state['prices_df'] = prices_df
        st.session_state['edited_df'] = edited_df
        st.success(f"Dados baixados com sucesso! {len(prices_df)} dias de negociação.")

# --- Processamento Principal ---
if 'prices_df' in st.session_state:
    prices_df = st.session_state['prices_df']
    # Re-lê as restrições da tabela atual (caso o usuário mude sem clicar em baixar de novo)
    current_constraints_df = edited_df.set_index("Ativo")

    # Preparar dicionários de limites
    min_weights = current_constraints_df["Min %"].to_dict()
    max_weights = current_constraints_df["Max %"].to_dict()

    # --- 2. Análise de Risco e Correlação ---
    st.divider()
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Matriz de Correlação")
        corr_fig = visualizer.plot_correlation_heatmap(prices_df)
        st.plotly_chart(corr_fig, use_container_width=True)

    with col2:
        st.subheader("Risco dos Ativos (Volatilidade)")
        mu, S = optimizer.calculate_metrics(prices_df)
        # Volatilidade individual (diagonal da matriz cov) anualizada
        vols = np.sqrt(np.diag(S))
        risk_data = pd.DataFrame({
            "Ativo": prices_df.columns,
            "Volatilidade Anual": vols,
            "Classificação": [data_loader.classify_risk(v) for v in vols]
        })
        st.dataframe(risk_data.style.format({"Volatilidade Anual": "{:.2%}"}), use_container_width=True)

    # --- 3. Otimização e Fronteira Eficiente ---
    st.divider()
    st.subheader("3. Otimização de Carteira")

    # Calcular pontos da fronteira para o gráfico
    ef_vols, ef_rets = optimizer.get_efficient_frontier_points(mu, S)

    # Interatividade: Escolher ponto na fronteira
    min_vol_frontier = min(ef_vols)
    max_vol_frontier = max(ef_vols)

    col_opt1, col_opt2 = st.columns([1, 3])

    with col_opt1:
        st.markdown("#### Definir Perfil de Risco")
        target_vol = st.slider(
            "Escolha a Volatilidade Alvo (Risco)",
            min_value=float(min_vol_frontier),
            max_value=float(max_vol_frontier),
            value=float(min_vol_frontier + 0.05),
            format="%.2f"
        )

        opt_method = st.radio("Método de Otimização", ["Maximizar Sharpe (Recomendado)", "Alvo de Volatilidade"])

    # Executar Otimização
    if opt_method == "Alvo de Volatilidade":
        weights, perf = optimizer.optimize_portfolio(mu, S, min_weights, max_weights, target_volatility=target_vol)
    else:
        weights, perf = optimizer.optimize_portfolio(mu, S, min_weights, max_weights)

    if weights:
        exp_ret, exp_vol, sharpe = perf

        with col_opt2:
            frontier_fig = visualizer.plot_efficient_frontier(ef_vols, ef_rets, exp_vol, exp_ret)
            st.plotly_chart(frontier_fig, use_container_width=True)

        # --- 4. Resultados Finais ---
        st.divider()
        st.subheader("📊 Sua Carteira Otimizada")

        # Métricas
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Retorno Esperado (a.a.)", f"{exp_ret:.2%}")
        m2.metric("Volatilidade (Risco a.a.)", f"{exp_vol:.2%}")
        m3.metric("Sharpe Ratio", f"{sharpe:.2f}")

        # Max Drawdown (Simulação histórica)
        max_dd = visualizer.calculate_max_drawdown(prices_df, weights)
        m4.metric("Max Drawdown Histórico", f"{max_dd:.2%}", help="Pior queda percentual do topo ao fundo no período analisado")

        # Gráfico de Pizza da Alocação
        weights_df = pd.DataFrame(pd.Series(weights), columns=["Peso"]).reset_index()
        weights_df.columns = ["Ativo", "Peso"]
        weights_df = weights_df[weights_df["Peso"] > 0.001] # Filtra pesos irrelevantes

        pie_fig = px.pie(weights_df, values='Peso', names='Ativo', title='Alocação Sugerida')
        st.plotly_chart(pie_fig, use_container_width=True)

    else:
        st.error("Não foi possível encontrar uma solução ótima com as restrições informadas (os limites min/max podem estar impossíveis de satisfazer matematicamente).")
