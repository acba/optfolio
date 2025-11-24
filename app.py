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
    # Nova funcionalidade: Taxa Livre de Risco
    rf_input = st.number_input(
        "Taxa Livre de Risco (Selic/CDI % a.a.)",
        value=10.50,
        step=0.25,
        help="Usada para calcular o Índice de Sharpe. Se estiver no Brasil, use a Selic atual."
    )
    risk_free_rate = rf_input / 100.0

    st.divider()

    end_date = datetime.today()
    start_date = st.date_input("Data de Início", value=end_date - timedelta(days=365*2))

    st.info("Dica: Para Tesouro Direto, use ETFs como proxy se possível (ex: IMAB11, IRFM11) ou tickers específicos se disponíveis no Yahoo Finance.")

    st.divider()
    initial_capital = st.number_input("Capital para Investir (R$)", min_value=100.0, value=10000.0, step=100.0)


# --- Passo 1: Entrada de Dados (Tabela Interativa) ---
st.subheader("1. Seleção de Ativos e Restrições")

# Inicializa o estado se não existir
if 'portfolio_data' not in st.session_state:
    default_data = [
        {"Ativo": "PETR4", "Min %": 0.0, "Max %": 0.5, "Retorno Esp. %": 0.0}, # Exemplo sem .SA para testar regex
        {"Ativo": "IVVB11", "Min %": 0.1, "Max %": 1.0, "Retorno Esp. %": 0.0},
        {"Ativo": "BTC-USD", "Min %": 0.0, "Max %": 0.1, "Retorno Esp. %": 0.0},
    ]
    st.session_state.portfolio_data = pd.DataFrame(default_data)

# --- Funcionalidade 3: Upload de Arquivo ---
col_up, col_info = st.columns([2, 1])
with col_up:
    uploaded_file = st.file_uploader("📂 Carregar Carteira (Excel/CSV)", type=["xlsx", "xls", "csv"])

if uploaded_file:
    try:
        if uploaded_file.name.endswith('.csv'):
            uploaded_df = pd.read_csv(uploaded_file)
        else:
            uploaded_df = pd.read_excel(uploaded_file)

        # Normalização básica de colunas
        uploaded_df.columns = [c.strip() for c in uploaded_df.columns]
        if "Retorno Esp. %" not in uploaded_df.columns:
            uploaded_df["Retorno Esp. %"] = 0.0

        # Verifica se as colunas necessárias existem
        required_cols = ["Ativo", "Min %", "Max %", "Retorno Esp. %"]
        if all(col in uploaded_df.columns for col in required_cols):
            st.session_state.portfolio_data = uploaded_df[required_cols]
            st.success("Carteira carregada com sucesso!")
        else:
            st.error(f"O arquivo deve conter as colunas: {required_cols}")
    except Exception as e:
        st.error(f"Erro ao ler arquivo: {e}")

# Tabela Editável
column_config = {
    "Min %": st.column_config.NumberColumn(min_value=0, max_value=1, format="%.3f", default=0.0),
    "Max %": st.column_config.NumberColumn(min_value=0, max_value=1, format="%.3f", default=1.0),
    "Retorno Esp. %": st.column_config.NumberColumn(
        label="Retorno Esperado (a.a) %",
        help="Opcional. Se 0, usa média histórica. Se quiser forçar uma projeção, digite aqui (ex: 0.15 para 15%).",
        format="%.3f", default=0.0
    ),
    "Ativo": st.column_config.TextColumn(help="Ex: PETR4, AAPL, BTC-USD")
}

# Renderiza o editor
edited_df = st.data_editor(
    st.session_state.portfolio_data,
    num_rows="dynamic",
    column_config=column_config,
    width="stretch"
)

# --- Funcionalidade 2: Tratar Valores Padrão (Min=0, Max=1) ---
# Se o usuário adicionou uma linha nova, ela vem com NaN (Vazio). Preenchemos aqui.
if edited_df is not None:
    needs_update = False

    # Preenche vazios de Min com 0.0
    if edited_df["Min %"].isna().any():
        edited_df["Min %"] = edited_df["Min %"].fillna(0.0)
        needs_update = True

    # Preenche vazios de Max com 1.0
    if edited_df["Max %"].isna().any():
        edited_df["Max %"] = edited_df["Max %"].fillna(1.0)
        needs_update = True

    # Preenche vazios de Retorno Esp. com 0.0
    if edited_df["Retorno Esp. %"].isna().any():
        edited_df["Retorno Esp. %%"] = edited_df["Retorno Esp. %"].fillna(0.0)
        needs_update = True

    if edited_df["Min %"].sum() > 1.01:
        st.error(f"❌ Erro: Soma dos mínimos ({edited_df['Min %'].sum():.1%}) excede 100%.")

    # Atualiza o dataframe visual para mostrar os números preenchidos (opcional, mas bom para UX)
    if needs_update:
        st.session_state.portfolio_data = edited_df
        st.rerun() # Recarrega a página para mostrar os zeros e uns preenchidos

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

    # Prepara Retornos Personalizados (se houver input > 0)
    custom_mu_dict = {}
    has_custom = False
    for ativo, row in current_constraints_df.iterrows():
        val = row.get("Retorno Esp. %", 0.0)
        if val != 0.0:
            custom_mu_dict[ativo] = val
            has_custom = True

    # 2. Métricas
    if has_custom:
        st.info("ℹ️ Usando Retornos Esperados definidos manualmente pelo usuário.")
        mu, S = optimizer.calculate_metrics(prices_df, custom_returns_dict=custom_mu_dict)
    else:
        st.info("ℹ️ Usando Retornos Baseados na Média Histórica.")
        mu, S = optimizer.calculate_metrics(prices_df)

    st.divider()
    # --- 2. Análise de Risco e Correlação ---
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Matriz de Correlação")
        corr_fig = visualizer.plot_correlation_heatmap(prices_df)
        st.plotly_chart(corr_fig, width="stretch")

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
        st.dataframe(risk_data.style.format({"Volatilidade Anual": "{:.2%}"}), width="stretch")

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
        weights, perf = optimizer.optimize_portfolio(mu, S, min_weights, max_weights, risk_free_rate, target_volatility=target_vol)
    else:
        weights, perf = optimizer.optimize_portfolio(mu, S, min_weights, max_weights, risk_free_rate)

    if weights:
        exp_ret, exp_vol, sharpe = perf

        with col_opt2:
            frontier_fig = visualizer.plot_efficient_frontier(ef_vols, ef_rets, exp_vol, exp_ret)
            st.plotly_chart(frontier_fig, width="stretch")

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
        st.plotly_chart(pie_fig, width="stretch")

        # --- NOVO: Tabela Quantitativa ---
        st.subheader("📋 Detalhamento da Alocação")

        # Cria dataframe a partir dos pesos
        allocation_df = pd.DataFrame(pd.Series(weights), columns=["Peso"])
        allocation_df.index.name = "Ativo"

        # Filtra ativos com peso irrelevante (< 0.1%)
        allocation_df = allocation_df[allocation_df["Peso"] > 0.001].copy()

        # Ordena do maior para o menor
        allocation_df = allocation_df.sort_values(by="Peso", ascending=False)

        # Calcula valor financeiro
        allocation_df["Valor (R$)"] = allocation_df["Peso"] * initial_capital

        # Formatação para exibição
        # Multiplicamos por 100 para mostrar porcentagem, mas mantemos o valor numérico para calculos se precisar
        display_df = allocation_df.copy()
        display_df["Peso"] = display_df["Peso"].apply(lambda x: f"{x:.2%}")
        display_df["Valor (R$)"] = display_df["Valor (R$)"].apply(lambda x: f"R$ {x:,.2f}")

        st.dataframe(
            display_df,
            width="stretch",
            column_config={
                "Ativo": st.column_config.TextColumn("Ativo", width="medium"),
                "Peso": st.column_config.TextColumn("Alocação Ideal"),
                "Valor (R$)": st.column_config.TextColumn("Valor a Aportar"),
            }
        )

        # Botão de download
        csv = allocation_df.to_csv().encode('utf-8')
        st.download_button(
            label="📥 Baixar Alocação em CSV",
            data=csv,
            file_name='minha_carteira_otimizada.csv',
            mime='text/csv',
        )

    else:
        st.error("Não foi possível encontrar uma solução ótima com as restrições informadas (os limites min/max podem estar impossíveis de satisfazer matematicamente).")
