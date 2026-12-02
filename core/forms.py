from django import forms

from .models import GuideCharacter


class CreateLinkForm(forms.Form):
    """Lets a candidate choose the guide character for their shareable link."""

    guide = forms.ModelChoiceField(
        queryset=GuideCharacter.objects.all(),
        widget=forms.RadioSelect,
        empty_label=None,
        label="Choose a guide to welcome the employer",
        error_messages={"required": "Please choose a guide."},
    )
