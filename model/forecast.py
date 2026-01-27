from services.predictor_service import PredictorService

def get_product_forecast(product_name, days=30):
    return PredictorService.train_and_predict(product_name, periods=days, freq='D')
