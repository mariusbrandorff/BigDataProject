from dataclasses import dataclass
import math
from algorithm.volatilityModel import predict_volatility, initial_variance


@dataclass(frozen=True)
class Model:
    omega: float
    alpha: float
    beta: float

class VolatilityAnalyser:
    def __init__(self):
        self.models: dict[str, Model] = {}
        self.variances: dict[str, float] = {}

    def update_model(self, asset_id: str, model: Model):
        self.models[asset_id] = model

    def analyse_model(self, asset_id: str, high: float, low: float) -> dict | None:
        
        if asset_id not in self.models:
            return None
        
        if low <= 0 or high < low:
            return None
        
        model = self.models[asset_id]
        
        observed_variance = math.log(high / low) ** 2 / (4*math.log(2))
        
        if asset_id not in self.variances:
            self.variances[asset_id] = initial_variance(model.omega, model.alpha, model.beta)
            
        predicted_variance = predict_volatility(model.omega, model.alpha, model.beta, observed_variance, self.variances[asset_id])
        
        self.variances[asset_id] = predicted_variance  # Update the stored variance for the asset for next observation
        
        return {
            "id": asset_id,
            "observed_variance": observed_variance,
            "predicted_variance": predicted_variance,
            "predicted_volatility": math.sqrt(predicted_variance)
        }
        