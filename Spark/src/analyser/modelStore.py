from dataclasses import dataclass
import math
from Spark.src.algorithm.volatilityModel import predict_volatility, initial_variance
from Spark.src.algorithm.parkison import calculate_parkison_volatility

@dataclass(frozen=True)
class VolatilityModel:
    omega: float
    alpha: float
    beta: float

class ModelStore:
    def __init__(self):
        self.models: dict[tuple[str, str], VolatilityModel] = {}
        self.variances: dict[tuple[str, str], float] = {}

    def update_model(self,topic: str, asset_id: str, model: VolatilityModel):
        self.models[(topic, asset_id)] = model

    def analyse_model(self,topic: str, asset_id: str, high: float, low: float) -> dict | None:
        key = (topic, asset_id)
        if key not in self.models:
            return None
        
        if low <= 0 or high < low:
            return None
        
        model = self.models[key]
        
        observed_variance = math.log(high / low) ** 2 / (4*math.log(2))
        
        if key not in self.variances:
            self.variances[key] = initial_variance(model.omega, model.alpha, model.beta)
            
        predicted_variance = predict_volatility(model.omega, model.alpha, model.beta, observed_variance, self.variances[key])
        
        return {
            "id": asset_id,
            "topic": topic,
            "observed_variance": observed_variance,
            "predicted_variance": predicted_variance,
            "predicted_volatility": math.sqrt(predicted_variance)
        }
        