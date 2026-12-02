"""Filtros de plantilla del conteo físico (TK-07; los reutiliza TK-11, punto 19).

Solo dan formato. Las palabras "Faltante", "Sobrante" y "Cuadra" las reutiliza el conteo
impreso de TK-11: en blanco y negro el color no se ve. url_para_resolver y nota_de_resolucion
(parte 2) arman el enlace al formulario de TK-04 que resuelve una diferencia (punto 15).
"""

from decimal import Decimal
from urllib.parse import urlencode

from django import template
from django.urls import reverse
from django.utils import timezone

from apps.inventario.templatetags.inventario_extras import dosis

register = template.Library()

MESES = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)


def _dia_y_mes(fecha) -> str:
    return f"{fecha.day} de {MESES[fecha.month - 1]}"


@register.filter
def periodo(conteo) -> str:
    """El período del conteo en palabras, sin depender del idioma activo.

    Ejemplos: "del 1 al 15 de octubre de 2026", "del 25 de septiembre al 5 de octubre de 2026",
    "del 15 de diciembre de 2026 al 15 de enero de 2027" y, de un solo día, "el 5 de octubre de
    2026".
    """
    inicio, fin = conteo.periodo_inicio, conteo.periodo_fin
    if inicio == fin:
        return f"el {_dia_y_mes(fin)} de {fin.year}"
    if (inicio.year, inicio.month) == (fin.year, fin.month):
        return f"del {inicio.day} al {_dia_y_mes(fin)} de {fin.year}"
    if inicio.year == fin.year:
        return f"del {_dia_y_mes(inicio)} al {_dia_y_mes(fin)} de {fin.year}"
    return f"del {_dia_y_mes(inicio)} de {inicio.year} al {_dia_y_mes(fin)} de {fin.year}"


@register.filter
def fecha_hora_larga(valor) -> str:
    """ "30 de septiembre de 2026 a las 21:30", en la hora del hogar. None da ""."""
    if valor is None:
        return ""
    local = timezone.localtime(valor)
    return f"{_dia_y_mes(local)} de {local.year} a las {local:%H:%M}"


@register.filter
def con_signo(diferencia) -> str:
    """ "+2", "−1" (signo menos U+2212, como el historial) o "0". None da ""."""
    if diferencia is None:
        return ""
    if diferencia > 0:
        return f"+{dosis(diferencia)}"
    if diferencia < 0:
        return f"−{dosis(-diferencia)}"
    return "0"


@register.filter
def resultado(diferencia) -> str:
    """La diferencia en palabras: "Faltante", "Sobrante" o "Cuadra". None da ""."""
    if diferencia is None:
        return ""
    if diferencia < 0:
        return "Faltante"
    return "Sobrante" if diferencia > 0 else "Cuadra"


@register.filter
def clase_diferencia(diferencia) -> str:
    """Clase de Bootstrap del resaltado: faltante en rojo, sobrante en amarillo, cuadra en verde."""
    if diferencia is None:
        return ""
    if diferencia < 0:
        return "text-bg-danger"
    return "text-bg-warning" if diferencia > 0 else "text-bg-success"


def url_para_resolver(*, renglon, conteo, volver: str) -> str:
    """El formulario de TK-04 que resuelve la diferencia, prellenado por la URL (punto 15).

    Es presentación, como las acciones de cada renglón de Existencias (TK-04): arma un enlace
    con lo que HU-03 (mecánica, paso 4) dice que se llena, y no decide nada. El servicio de
    inventario vuelve a validar todo al guardar. Vive aquí, y no en views.py, para probarlo sin
    HTTP en test_templatetags.py (revisión de f064942, m3).

    Faltante: una Baja de la diferencia, con el motivo por elegir (merma, rotura, consumo no
    registrado...). Sobrante: una Entrada con origen OTRO y "Conteo físico #N" como quien la
    entregó, solo si la Entidad y el Medicamento están activos (como "Entrada" en Existencias:
    si no, el servicio la rechazaría). Las 2 llevan la nota "Diferencia del conteo #N", volver,
    para que "Cancelar" regrese al conteo, y siguiente, con la misma ruta, para que guardar
    también vuelva a él (revisión manual de TK-07, 1.2). Sin diferencia, o pendiente, "".

    Ejemplo, con el mock (conteo 2, Omeprazol 58 contra 59):
        "/inventario/bajas/?origen=1&medicamento=5&cantidad=1"
        "&nota=Diferencia+del+conteo+%232&volver=%2Fconteos%2F2%2F&siguiente=%2Fconteos%2F2%2F"
    """
    diferencia = renglon.diferencia
    if not diferencia:  # None (pendiente) o 0 (cuadra)
        return ""
    nota = nota_de_resolucion(conteo)
    if diferencia < 0:
        ruta = reverse("inventario:baja")
        datos = {
            "origen": conteo.entidad_id,
            "medicamento": renglon.medicamento.pk,
            "cantidad": dosis(-diferencia),
            "nota": nota,
        }
    else:
        if not (conteo.entidad.activa and renglon.medicamento.activo):
            return ""
        ruta = reverse("inventario:entrada")
        datos = {
            "destino": conteo.entidad_id,
            "medicamento": renglon.medicamento.pk,
            "cantidad": dosis(diferencia),
            "origen_entrada": "OTRO",
            "entregado_por": f"Conteo físico #{conteo.pk}",
            "nota": nota,
        }
    return f"{ruta}?{urlencode({**datos, 'volver': volver, 'siguiente': volver})}"


def nota_de_resolucion(conteo) -> str:
    """La nota de los Movimientos que resuelven sus diferencias: "Diferencia del conteo #2".

    movimientos_del_conteo (selectors.py) busca este mismo texto: si cambia uno sin el otro,
    test_movimientos_del_conteo falla.
    """
    return f"Diferencia del conteo #{conteo.pk}"


def resumen_de_lo_registrado(*, diferencia, resoluciones) -> str:
    """Lo registrado contra la diferencia del renglón (revisión manual de TK-07, 1.2 y 1.5).

    Solo da formato: no decide si la diferencia está resuelta, y la foto del renglón no cambia
    (HU-03). resoluciones son las Resolucion que ya eligió la pantalla por el signo (bajas para
    un faltante, entradas para un sobrante). Sin diferencia (None o 0) o sin resoluciones, "".
    Vive aquí, y no en views.py, para probarlo sin HTTP y para que lo reutilice TK-11.

    El texto empieza por "Movimientos registrados", y no por "Registrado", para que no se
    confunda con "Registradas: 33", que es la foto del saldo (revisión acotada de 587f388).

    Ejemplos:
        "Movimientos registrados: 1 de 1 dosis · completo"
        "Movimientos registrados: 2 de 5 dosis · faltan 3 por registrar"
        "Movimientos registrados: 33 de 32.5 dosis · 0.5 de más"
    """
    if not diferencia or not resoluciones:
        return ""
    objetivo = abs(diferencia)
    suma = sum((r.cantidad for r in resoluciones), start=Decimal("0"))
    if suma == objetivo:
        estado = "completo"
    elif suma < objetivo:
        estado = f"faltan {dosis(objetivo - suma)} por registrar"
    else:
        estado = f"{dosis(suma - objetivo)} de más"
    return f"Movimientos registrados: {dosis(suma)} de {dosis(objetivo)} dosis · {estado}"
