from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


@register.filter
def trim_zeros(value):
    """Strip insignificant trailing zeros from a Decimal for display
    (1.000 -> 1, 0.500 -> 0.5), while keeping it a Decimal so the template
    engine still applies locale-aware formatting (comma decimal separator).
    """
    if value in (None, ''):
        return ''
    try:
        normalized = Decimal(value).normalize()
    except InvalidOperation:
        return value
    _, _, exponent = normalized.as_tuple()
    if exponent > 0:
        normalized = normalized.quantize(Decimal(1))
    return normalized
