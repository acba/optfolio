import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np

def plot_correlation_heatmap(df):
    corr = df.corr()
    fig = px.imshow(corr, text_auto=True, aspect="auto",
                    title="Matriz de Correlação dos Ativos",
                    color_continuous_scale='RdBu_r', origin='lower')
    return fig

def plot_efficient_frontier(ef_vols, ef_rets, user_vol=None, user_ret=None):
    fig = go.Figure()

    # Linha da Fronteira
    fig.add_trace(go.Scatter(x=ef_vols, y=ef_rets, mode='lines', 
                             name='Fronteira Eficiente',
                             line=dict(color='blue', width=2)))

    # Ponto do Usuário (Portfolio Otimizado)
    if user_vol and user_ret:
        fig.add_trace(go.Scatter(x=[user_vol], y=[user_ret], mode='markers',
                                 name='Seu Portfólio Otimizado',
                                 marker=dict(color='red', size=12, symbol='star')))

    fig.update_layout(title='Fronteira Eficiente de Markowitz',
                      xaxis_title='Volatilidade (Risco Annualizado)',
                      yaxis_title='Retorno Esperado (Anualizado)',
                      template='plotly_white')
    return fig

def calculate_max_drawdown(prices_df, weights):
    """
    Calcula o Max Drawdown do portfólio simulado com os pesos otimizados.
    """
    # Retornos diários dos ativos
    returns = prices_df.pct_change().dropna()
    
    # Retorno diário do portfólio ponderado
    portfolio_returns = (returns * pd.Series(weights)).sum(axis=1)
    
    # Retorno acumulado
    cum_returns = (1 + portfolio_returns).cumprod()
    
    # Drawdown calculation
    running_max = cum_returns.cummax()
    drawdown = (cum_returns - running_max) / running_max
    max_dd = drawdown.min()
    
    return max_dd
