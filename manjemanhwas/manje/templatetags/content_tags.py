from django import template
from ..models import Series
from django.db.models import Q

register = template.Library()


@register.simple_tag(takes_context=True)
def get_poem_series(context, limit=8):
    """Return recent poem Series.

    - For anonymous/readers: return published poems.
    - For authenticated creators: include their own drafts as well.
    """
    try:
        user = context.get('request').user if context.get('request') else None
        qs = Series.objects.filter(content_type=Series.CONTENT_POEM)
        if user and user.is_authenticated:
            # If creator, include their own series (even drafts); otherwise only published
            try:
                profile = getattr(user, 'userprofile', None)
                if profile and profile.role == profile.ROLE_CREATOR:
                    # include published plus series authored by this user
                    qs = qs.filter(Q(status=Series.STATUS_PUBLISHED) | Q(author=user))
                else:
                    qs = qs.filter(status=Series.STATUS_PUBLISHED)
            except Exception:
                qs = qs.filter(status=Series.STATUS_PUBLISHED)
        else:
            qs = qs.filter(status=Series.STATUS_PUBLISHED)
        return qs.order_by('-created_at')[:limit]
    except Exception:
        return Series.objects.none()
