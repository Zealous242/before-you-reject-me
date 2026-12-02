from .models import GuideCharacter


def guide(request):
    """
    Make the employer's guide character available to every template.

    If the employer arrived through a candidate link, that link's guide is
    remembered in the session; otherwise the default guide is used.
    """
    guide_obj = None
    slug = request.session.get("guide_slug")
    if slug:
        guide_obj = GuideCharacter.objects.filter(slug=slug).first()
    if guide_obj is None:
        guide_obj = GuideCharacter.objects.filter(is_default=True).first() or GuideCharacter.objects.first()
    return {"guide": guide_obj}
