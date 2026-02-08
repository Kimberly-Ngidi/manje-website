from django import template

register = template.Library()


@register.filter
def has_role(user, role):
    """Template filter: returns True if `user` has `userprofile.role == role`.

    We use a defensive try/except because older users (pre-change) might not
    have a profile yet. The signal in models.py creates profiles on user
    creation going forward.
    """
    try:
        return user.is_authenticated and getattr(user, 'userprofile', None) and user.userprofile.role == role
    except Exception:
        return False
