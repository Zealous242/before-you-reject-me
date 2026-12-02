"""Template helpers for accessible form fields."""

from django import template

register = template.Library()


@register.filter
def accessible(field):
    """
    Render a form field's input with its hint and error linked by
    aria-describedby, and aria-invalid set when it has errors.
    Usage: {{ form.email|accessible }}
    """
    described_by = []
    if field.help_text:
        described_by.append(f"{field.auto_id}-hint")
    if field.errors:
        described_by.append(f"{field.auto_id}-error")
    attrs = {"class": "form-control form-control-lg"}
    if described_by:
        attrs["aria-describedby"] = " ".join(described_by)
    if field.errors:
        attrs["aria-invalid"] = "true"
    return field.as_widget(attrs=attrs)
