import pandas as pd
import numpy as np
from pypfopt import EfficientFrontier, risk_models, expected_returns
from pypfopt import objective_functions

def calculate_metrics(prices_df):
    """
    Calcula retorno esperado (mu) e matriz de covariância (S).
    """
    # Retorno esperado baseada na média histórica
    mu = expected_returns.mean_historical_return(prices_df)
    # Matriz de covariância (Shrinkage para maior robustez)
    S = risk_models.CovarianceShrinkage(prices_df).ledoit_wolf()
    return mu, S

def optimize_portfolio(mu, S, min_weights, max_weights, target_volatility=None):
    """
    Otimiza o portfólio dados os limites.
    Se target_volatility for passado, busca o melhor retorno para esse risco.
    Caso contrário, busca o Max Sharpe Ratio.
    """
    # Cria a fronteira eficiente
    ef = EfficientFrontier(mu, S)

    # Define as restrições (limits) para cada ativo
    # PyPortfolioOpt espera um dicionário ou tupla. Vamos iterar.
    weight_bounds = []
    assets = mu.index.tolist()

    # Mapeia os limites definidos pelo usuário
    for asset in assets:
        # Pega min/max do dicionário, ou default 0/1
        mn = min_weights.get(asset, 0.0)
        mx = max_weights.get(asset, 1.0)
        weight_bounds.append((mn, mx))

    # Aplica restrições de peso individual
    # Nota: pypfopt aceita uma lista de tuplas (min, max) na mesma ordem dos ativos
    ef = EfficientFrontier(mu, S, weight_bounds=weight_bounds)

    try:
        if target_volatility:
            # Otimiza para um risco alvo (ponto escolhido na fronteira)
            weights = ef.efficient_risk(target_volatility)
        else:
            # Otimiza para Sharpe Ratio (padrão)
            weights = ef.max_sharpe()

        cleaned_weights = ef.clean_weights()
        perf = ef.portfolio_performance(verbose=False)

        return cleaned_weights, perf
    except Exception as e:
        return None, str(e)

def get_efficient_frontier_points(mu, S, num_points=100):
    """
    Gera pontos para plotar a curva da Fronteira Eficiente.
    Ignora restrições complexas aqui apenas para desenhar a curva teórica "sem amarras"
    ou aplica as restrições padrão (0 a 1) para visualização.
    """
    ef = EfficientFrontier(mu, S)

    # Calcula risco mínimo e máximo teórico
    min_vol_ef = EfficientFrontier(mu, S)
    min_vol_ef.min_volatility()
    min_vol = min_vol_ef.portfolio_performance()[1]

    # Define um range de volatilidades
    max_vol = min_vol * 3 # Heurística para o gráfico

    risk_range = np.linspace(min_vol, max_vol, num_points)
    returns = []
    vols = []

    for risk in risk_range:
        ef_temp = EfficientFrontier(mu, S)
        try:
            ef_temp.efficient_risk(risk)
            ret, vol, _ = ef_temp.portfolio_performance()
            returns.append(ret)
            vols.append(vol)
        except:
            pass

    return vols, returns
