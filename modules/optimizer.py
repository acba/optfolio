import pandas as pd
import numpy as np
from pypfopt import EfficientFrontier, risk_models, expected_returns

def calculate_metrics(prices_df, custom_returns_dict=None):
    """
    Calcula retorno esperado (mu) e matriz de covariância (S).
    Se custom_returns_dict for fornecido, usa esses valores para mu.
    """
    # 1. Matriz de Covariância (Shrinkage para maior robustez)
    S = risk_models.CovarianceShrinkage(prices_df).ledoit_wolf()

    # 2. Retorno Esperado
    # Calcula histórico primeiro para ter a base dos índices correta
    mu_historical = expected_returns.mean_historical_return(prices_df)

    if custom_returns_dict:
        # Cria uma série com os mesmos índices (ativos) do histórico
        mu = mu_historical.copy()
        for asset, value in custom_returns_dict.items():
            # O dicionário vem com nomes simples ou com .SA?
            # Vamos tentar casar com o índice do DataFrame de preços
            if asset in mu.index:
                mu[asset] = value
            elif f"{asset}.SA" in mu.index:
                mu[f"{asset}.SA"] = value
            elif asset.replace(".SA", "") in mu.index:
                mu[asset.replace(".SA", "")] = value
    else:
        mu = mu_historical

    return mu, S

def get_constraint_value(asset_name, constraints_dict, default_value):
    """
    Função auxiliar para buscar o limite no dicionário.
    Tenta buscar pelo nome exato (Ex: PETR4.SA).
    Se falhar, tenta buscar pelo nome sem sufixo (Ex: PETR4).
    """
    # 1. Tenta busca exata
    if asset_name in constraints_dict:
        return constraints_dict[asset_name]

    # 2. Tenta busca sem sufixo .SA
    simple_name = asset_name.replace(".SA", "")
    if simple_name in constraints_dict:
        return constraints_dict[simple_name]

    # 3. Retorna padrão se não encontrar nada
    return default_value

def optimize_portfolio(mu, S, min_weights, max_weights, risk_free_rate=0.0, target_volatility=None):
    """
    Otimiza o portfólio considerando a Taxa Livre de Risco correta.
    """
    # Cria a fronteira
    ef = EfficientFrontier(mu, S, weight_bounds=(0, 1))

    # Define restrições
    weight_bounds = []
    assets = mu.index.tolist()

    for asset in assets:
        mn = get_constraint_value(asset, min_weights, 0.0)
        mx = get_constraint_value(asset, max_weights, 1.0)
        weight_bounds.append((mn, mx))

    ef = EfficientFrontier(mu, S, weight_bounds=weight_bounds)

    try:
        if target_volatility:
            weights = ef.efficient_risk(target_volatility)
        else:
            # Aqui passamos a risk_free_rate para o cálculo do Sharpe ficar correto
            weights = ef.max_sharpe(risk_free_rate=risk_free_rate)

        cleaned_weights = ef.clean_weights()
        # Passamos a risk_free_rate também para o cálculo de performance de saída
        perf = ef.portfolio_performance(verbose=False, risk_free_rate=risk_free_rate)

        return cleaned_weights, perf
    except Exception as e:
        return None, str(e)

def get_efficient_frontier_points(mu, S, num_points=100):
    """
    Gera pontos para plotar a curva da Fronteira Eficiente.
    """
    # Calcula risco mínimo global para definir o início do eixo X
    min_vol_ef = EfficientFrontier(mu, S)
    min_vol_ef.min_volatility()
    min_vol = min_vol_ef.portfolio_performance()[1]

    # Define um range de volatilidades para desenhar o gráfico
    # Multiplicamos por 2.5 para dar margem visual
    max_vol = min_vol * 2.5

    risk_range = np.linspace(min_vol, max_vol, num_points)
    returns = []
    vols = []

    for risk in risk_range:
        ef_temp = EfficientFrontier(mu, S)
        try:
            # Tenta encontrar o melhor retorno para esse nível de risco
            ef_temp.efficient_risk(risk)
            ret, vol, _ = ef_temp.portfolio_performance()
            returns.append(ret)
            vols.append(vol)
        except:
            pass

    return vols, returns