import yfinance as yf
import pandas as pd
import streamlit as st

@st.cache_data(ttl=3600)
def get_market_data(tickers, start_date, end_date):
    """
    Baixa dados do Yahoo Finance.
    Corrige problema de colunas 'Adj Close' vs 'Close'.
    """
    if not tickers:
        return pd.DataFrame()

    formatted_tickers = [t.upper().strip() for t in tickers]

    try:
        # CORREÇÃO AQUI: auto_adjust=False garante que 'Adj Close' seja retornado separadamente
        data_full = yf.download(formatted_tickers, start=start_date, end=end_date, auto_adjust=False)

        # Verifica se 'Adj Close' existe, senão usa 'Close' (fallback)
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

    # Se baixou apenas um ativo, o Pandas pode retornar uma Series, transformamos em DataFrame
    if isinstance(data, pd.Series):
        data = data.to_frame()
        data.columns = formatted_tickers # Garante o nome da coluna correto

    # Remove colunas vazias
    data.dropna(axis=1, how='all', inplace=True)

    return data

def classify_risk(volatility):
    """Classifica o ativo baseado na volatilidade anualizada."""
    if volatility < 0.10:
        return "Baixo"
    elif volatility < 0.25:
        return "Médio"
    else:
        return "Alto"