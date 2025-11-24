import yfinance as yf
import pandas as pd
import streamlit as st
import re  # Nova importação necessária

@st.cache_data(ttl=3600)
def get_market_data(tickers, start_date, end_date):
    """
    Baixa dados do Yahoo Finance.
    - Adiciona sufixo .SA automaticamente para ativos brasileiros (ex: PETR4 -> PETR4.SA).
    - Corrige problema de colunas 'Adj Close' vs 'Close'.
    """
    if not tickers:
        return pd.DataFrame()

    formatted_tickers = []
    # Regex: Começa com 4 letras, segue com 1 ou 2 dígitos e termina aí.
    # Ex: PETR4, VALE3, HGLG11
    br_stock_pattern = re.compile(r'^[A-Za-z]{4}\d{1,2}$')

    for t in tickers:
        clean_t = t.strip().upper()
        # Se bater com o padrão e não tiver ponto ainda, adiciona .SA
        if br_stock_pattern.match(clean_t) and ".SA" not in clean_t:
            clean_t += ".SA"
        formatted_tickers.append(clean_t)

    try:
        # auto_adjust=False para garantir acesso aos dados brutos se necessário
        data_full = yf.download(formatted_tickers, start=start_date, end=end_date, auto_adjust=False)

        # Lógica de fallback para colunas
        if 'Adj Close' in data_full:
            data = data_full['Adj Close']
        elif 'Close' in data_full:
            data = data_full['Close']
        else:
            st.error("Colunas de preço não encontradas no retorno do Yahoo Finance.")
            return pd.DataFrame()

    except Exception as e:
        st.error(f"Erro ao baixar dados: {e}")
        return pd.DataFrame()

    if isinstance(data, pd.Series):
        data = data.to_frame()
        # Garante que o nome da coluna seja o ticker formatado
        if formatted_tickers:
             data.columns = formatted_tickers

    data.dropna(axis=1, how='all', inplace=True)

    return data

def classify_risk(volatility):
    """
    Classifica o ativo baseado na volatilidade anualizada (Desvio Padrão).
    Escala de 5 níveis.
    """
    if volatility < 0.05: # < 5% (Ex: Renda Fixa Curto Prazo)
        return "Muito Baixo"
    elif volatility < 0.15: # 5% a 15% (Ex: Ações Defensivas / Indices Globais)
        return "Baixo"
    elif volatility < 0.25: # 15% a 25% (Ex: Ações Blue Chips BR)
        return "Moderado"
    elif volatility < 0.40: # 25% a 40% (Ex: Small Caps, Tech Volátil)
        return "Alto"
    else: # > 40% (Ex: Criptomoedas, Ações em crise)
        return "Muito Alto"
