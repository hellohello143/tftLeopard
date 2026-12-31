"""Opt-in frozen HUD V2.2 entrypoint for the exact source viewport router."""
from __future__ import annotations
import native720_viewport_exact as model

def benchmark_response(response):
    """Translate one explicit abstention status; never alter predictions."""
    if not isinstance(response, dict) or response.get('status') != 'unsupported_source_viewport':
        return response
    route = response.get('source_route')
    fields = response.get('fields')
    if (
        'game_state' not in response
        or response['game_state'] is not None
        or not isinstance(route, dict)
        or route.get('eligible') is not False
        or not isinstance(route.get('reason'), str)
        or not route['reason']
        or not isinstance(fields, dict)
        or set(fields) != set(model.F)
        or any(
            not isinstance(field, dict)
            or 'value' not in field or field['value'] is not None
            or 'roi' not in field or field['roi'] is not None
            or field.get('reason') != route['reason']
            or field.get('attempts') != []
            or field.get('accepted_game_state') is not None
            or field.get('visibility_reason') is not None
            for field in fields.values()
        )
    ):
        raise ValueError('source viewport refusal must contain only empty field evidence')
    return {**response, 'status': 'unsupported_viewport'}

def predict(image):
    return benchmark_response(model.predict(image))

def configure():
    model.configure()
    return predict
