
def predict_volatility(omega: float, alpha: float, beta: float, observed_variance: float, historical_variance: float):
    return omega + alpha * observed_variance + beta * historical_variance

def initial_variance(omega: float, alpha: float, beta: float):
    return omega / (1 - alpha - beta)