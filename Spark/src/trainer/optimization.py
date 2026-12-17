
import numpy as np
from scipy.optimize import minimize
from src.algorithm.volatilityModel import predict_volatility


def fitParameters(observed_variances):
    observed_variances = np.asarray(observed_variances, dtype=float)

    if len(observed_variances) < 2:
           raise ValueError("At least two observations are required")

    if not np.all(np.isfinite(observed_variances)):
        raise ValueError("Variances contain NaN or infinite values")

    if np.any(observed_variances <= 0):
        raise ValueError("Variances must be positive")

    def loss(params):
        omega, alpha, beta = params
        previous_variance = np.mean(observed_variances)
        total_loss = 0.0

        for t in range(1, len(observed_variances)):
            prediction = predict_volatility(
                omega,
                alpha,
                beta,
                observed_variances[t - 1],
                previous_variance
            )

            if prediction <= 0 or not np.isfinite(prediction):
                return 1e100

            actual = observed_variances[t]
            total_loss += np.log(prediction) + actual / prediction
            previous_variance = prediction

        return total_loss / (len(observed_variances) - 1)

    result = minimize(
        loss,
        x0=[0.00001, 0.05, 0.90],
        method="SLSQP",
        bounds=[
            (1e-10, None),
            (0, None),
            (0, None)
        ],
        constraints=[
            {
                "type": "ineq",
                "fun": lambda x: 1 - x[1] - x[2] - 1e-6
            }
        ]
    )

    if not result.success:
        raise RuntimeError(f"Optimization failed: {result.message}")

    omega, alpha, beta = result.x

    return {
        "omega": float(omega),
        "alpha": float(alpha),
        "beta": float(beta),
        "persistence": float(alpha + beta),
        "loss": float(result.fun)
    }
