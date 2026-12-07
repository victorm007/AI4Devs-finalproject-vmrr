"""Ajustes de DRF al contrato de la API (readme, secciones 4.1 y 4.2; ADR-0019, ADR-0022)."""

from rest_framework.authentication import SessionAuthentication
from rest_framework.negotiation import BaseContentNegotiation


class SesionDjango(SessionAuthentication):
    """La sesión de Django de las pantallas, con 401 en lugar de 403 cuando no hay sesión.

    DRF responde 403 a una petición sin credenciales si la primera clase de autenticación no
    da la cabecera WWW-Authenticate (APIView.handle_exception). El contrato pide
    401 NO_AUTENTICADO (sección 4.2), y RFC 9110 exige WWW-Authenticate en un 401.

    Ejemplo: GET /api/v1/existencias sin la cookie sessionid -> 401, con
    WWW-Authenticate: Session realm="api".
    """

    def authenticate_header(self, request):
        return 'Session realm="api"'


class SoloJson(BaseContentNegotiation):
    """Siempre JSON, sin mirar Accept ni ?format= (sección 4.1).

    Con la negociación de DRF, Accept: application/problem+json o text/html sin */* darían
    406 Not Acceptable, que el contrato no tiene. El único renderizador es JSONRenderer y el
    único parser, JSONParser (REST_FRAMEWORK en settings); select_parser lo usará la V2, que
    lee cuerpos JSON.
    """

    def select_parser(self, request, parsers):
        return parsers[0]

    def select_renderer(self, request, renderers, format_suffix=None):
        return renderers[0], renderers[0].media_type
