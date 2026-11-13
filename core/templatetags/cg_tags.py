"""Custom template filters and tags (Unit III - Template tags)."""
from django import template

register = template.Library()

RESULT_CLASSES = {"genuine": "ok", "suspicious": "warn", "counterfeit": "bad",
                  "active": "ok", "sold": "info", "flagged": "warn", "recalled": "bad",
                  "open": "info", "investigating": "warn", "confirmed": "bad", "dismissed": "muted"}

RESULT_ICONS = {"genuine": "✔", "suspicious": "⚠", "counterfeit": "✖"}


@register.filter
def badge_class(value):
    """{{ scan.result|badge_class }} → css modifier for a coloured badge."""
    return RESULT_CLASSES.get(str(value).lower(), "muted")


@register.filter
def result_icon(value):
    return RESULT_ICONS.get(str(value).lower(), "•")


@register.filter
def risk_level(score):
    score = int(score or 0)
    if score >= 80:
        return "High"
    if score >= 40:
        return "Medium"
    return "Low"


@register.filter
def mask(value, visible=4):
    """Hide all but the last characters: {{ unit.secret_code|mask }} → ****WXYZ"""
    value = str(value or "")
    visible = int(visible)
    return "•" * max(len(value) - visible, 0) + value[-visible:]


@register.simple_tag(takes_context=True)
def active(context, url_name_prefix):
    """{% active 'products:' %} returns 'active' when the current URL is in that namespace."""
    match = getattr(context.get("request"), "resolver_match", None)
    if match and match.view_name.startswith(url_name_prefix):
        return "active"
    return ""


@register.inclusion_tag("partials/stat_card.html")
def stat_card(label, value, tone="info"):
    return {"label": label, "value": value, "tone": tone}
