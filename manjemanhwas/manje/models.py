from django.db import models
from django.conf import settings
from django.utils.text import slugify
from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.db.models import Avg


class Series(models.Model):
    STATUS_DRAFT = 'draft'
    STATUS_PUBLISHED = 'published'
    STATUS_CHOICES = [
        (STATUS_DRAFT, 'Draft'),
        (STATUS_PUBLISHED, 'Published'),
    ]

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField(blank=True)
    # Content type allows creators to mark whether this Series is a Story, Book or Poem
    CONTENT_STORY = 'story'
    CONTENT_BOOK = 'book'
    CONTENT_POEM = 'poem'
    CONTENT_TYPE_CHOICES = [
        (CONTENT_STORY, 'Story'),
        (CONTENT_BOOK, 'Book'),
        (CONTENT_POEM, 'Poem'),
    ]
    content_type = models.CharField(max_length=20, choices=CONTENT_TYPE_CHOICES, default=CONTENT_STORY)
    # Optional cover image for series (creators may upload artwork)
    cover_image = models.ImageField(upload_to='covers/', null=True, blank=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='series')
    categories = models.ManyToManyField('Category', blank=True, related_name='series')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:200]
            slug = base
            n = 1
            while Series.objects.filter(slug=slug).exists():
                slug = f"{base}-{n}"
                n += 1
            self.slug = slug
        super().save(*args, **kwargs)


# Extend user data with a lightweight profile containing role information.
# We don't change AUTH_USER_MODEL to avoid migration complexity; instead we
# attach a OneToOne profile that is created automatically for new users.
class UserProfile(models.Model):
    ROLE_READER = 'reader'
    ROLE_CREATOR = 'creator'
    ROLE_CHOICES = [
        (ROLE_READER, 'Reader'),
        (ROLE_CREATOR, 'Creator'),
    ]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='userprofile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_READER)
    # Additional creator profile fields
    display_name = models.CharField(max_length=150, blank=True)
    bio = models.TextField(blank=True)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    followers_count = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.user.username} ({self.role})"

    @property
    def published_stories_count(self):
        # Count published Series authored by this user
        try:
            return self.user.series.filter(status=Series.STATUS_PUBLISHED).count()
        except Exception:
            return 0


# Signal: ensure a UserProfile exists for every user. Default role is 'reader'.
@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def ensure_userprofile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)



class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)

    class Meta:
        verbose_name_plural = 'categories'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)[:110]
            slug = base
            n = 1
            while Category.objects.filter(slug=slug).exists():
                slug = f"{base}-{n}"
                n += 1
            self.slug = slug
        super().save(*args, **kwargs)


class Chapter(models.Model):
    series = models.ForeignKey(Series, on_delete=models.CASCADE, related_name='chapters')
    title = models.CharField(max_length=200, blank=True)
    number = models.PositiveIntegerField()
    slug = models.SlugField(max_length=220, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    # soft-delete flags
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    deleted_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='deleted_chapters')

    class Meta:
        ordering = ['number']
        unique_together = ('series', 'number')

    def __str__(self):
        return f"{self.series.title} - Chapter {self.number}"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(f"{self.series.title}-{self.number}")[:220]
        super().save(*args, **kwargs)


def page_image_upload_to(instance, filename):
    return f"pages/series_{instance.chapter.series.id}/chapter_{instance.chapter.id}/{filename}"


class Page(models.Model):
    chapter = models.ForeignKey(Chapter, on_delete=models.CASCADE, related_name='pages')
    image = models.ImageField(upload_to=page_image_upload_to)
    order = models.PositiveIntegerField(default=0)
    # soft-delete flags for pages
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    deleted_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='deleted_pages')

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"Page {self.order} - {self.chapter}"


class ModerationLog(models.Model):
    ACTION_DELETE = 'delete'
    ACTION_RESTORE = 'restore'
    ACTION_CHOICES = [
        (ACTION_DELETE, 'Delete'),
        (ACTION_RESTORE, 'Restore'),
    ]

    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    target_type = models.CharField(max_length=50)  # e.g. 'chapter' or 'page'
    target_id = models.IntegerField()
    summary = models.CharField(max_length=255, blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_action_display()} {self.target_type}#{self.target_id} by {self.user} at {self.timestamp}"


class Follow(models.Model):
    """Represents a follower relationship: `follower` follows `author`."""
    follower = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='follows')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='followers')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('follower', 'author')

    def __str__(self):
        return f"{self.follower} -> {self.author}"


class Rating(models.Model):
    """Rating for a Series by a user (1-5)."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='ratings')
    series = models.ForeignKey(Series, on_delete=models.CASCADE, related_name='ratings')
    score = models.PositiveSmallIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'series')

    def __str__(self):
        return f"{self.user} rated {self.series} = {self.score}"


class SeriesReaction(models.Model):
    REACTION_LIKE = 'like'
    REACTION_CRY = 'cry'
    REACTION_ANGRY = 'angry'
    REACTION_SHIP = 'ship'
    REACTION_CHOICES = [
        (REACTION_LIKE, 'Like'),
        (REACTION_CRY, 'Cry'),
        (REACTION_ANGRY, 'Angry'),
        (REACTION_SHIP, 'Ship them'),
    ]

    series = models.ForeignKey(Series, on_delete=models.CASCADE, related_name='reactions')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='series_reactions')
    reaction = models.CharField(max_length=20, choices=REACTION_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('series', 'user')

    def __str__(self):
        return f"{self.user} reacted {self.reaction} on {self.series}"


class SeriesComment(models.Model):
    series = models.ForeignKey(Series, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='series_comments')
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Comment by {self.user} on {self.series}"


def series_average_rating(series):
    agg = series.ratings.aggregate(avg=Avg('score'))
    return agg['avg'] or 0

Series.average_rating = property(lambda self: series_average_rating(self))
Series.rating_count = property(lambda self: self.ratings.count())
