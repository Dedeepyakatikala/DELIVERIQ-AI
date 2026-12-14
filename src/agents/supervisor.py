from time import perf_counter

from src.agents.schemas import AgentTrace
from src.agents.tools import calculate_order_features, validate_order
from src.models.predict import DeliveryPredictor
from src.models.explain import explain_prediction
from src.rag.retriever import TfidfRetriever


class Supervisor:
    def __init__(self):
        self.traces: list[AgentTrace] = []
        self.predictor = DeliveryPredictor()
        self.retriever = TfidfRetriever()

    def analyze(self, order: dict) -> dict:
        traces = []

        start = perf_counter()
        validated, errors = validate_order(order)
        traces.append(AgentTrace(agent='Data Intelligence Agent', task='Validate and engineer order data', status='completed' if not errors else 'failed', input_summary={'order_id': order.get('order_id')}, output_summary={'errors': errors}, duration_ms=(perf_counter() - start) * 1000, errors=errors))
        if errors:
            return {'status': 'invalid', 'errors': errors, 'agents': traces}

        start = perf_counter()
        prediction, availability = self.predictor.predict(validated)
        traces.append(AgentTrace(agent='Delivery Prediction Agent', task='Predict delivery duration', status='completed', input_summary={'stage': 'order-placement-estimate'}, output_summary={'predicted_minutes': round(prediction, 2), **availability}, duration_ms=(perf_counter() - start) * 1000))

        start = perf_counter()
        import pandas as pd
        from src.features.feature_engineering import add_prediction_features
        frame = add_prediction_features(pd.DataFrame([validated])).iloc[0].to_dict()
        contributions = explain_prediction(self.predictor.model, frame)
        traces.append(AgentTrace(agent='Delay Explanation Agent', task='Attribute major delay factors', status='completed', input_summary={'model_version': 'trained-artifact'}, output_summary={'top_contributors': contributions[:4]}, duration_ms=(perf_counter() - start) * 1000))

        start = perf_counter()
        retrieved = self.retriever.retrieve('delivery delay operations traffic preparation peak festival', limit=2)
        traces.append(AgentTrace(agent='RAG Knowledge Agent', task='Retrieve project guidance', status='completed', output_summary={'sources': [item['source'] for item in retrieved]}, duration_ms=(perf_counter() - start) * 1000))

        return {
            'status': 'completed',
            'predicted_delivery_time_min': round(prediction, 2),
            'model_version': 'trained-artifact',
            'contributing_factors': contributions[:8],
            'caveats': ['Attribution is model-based, not causal.', 'External weather, routing, and traffic values are optional.'],
            'knowledge_sources': retrieved,
            'agents': traces,
        }
