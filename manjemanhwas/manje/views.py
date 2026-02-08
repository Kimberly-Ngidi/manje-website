from django.shortcuts import get_object_or_404, render
from .models import Series, Chapter, Category, SeriesReaction, SeriesComment
from django.contrib.auth import get_user_model
from django.shortcuts import redirect

User = get_user_model()
from django.contrib.auth import login, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from .forms import RegisterForm, SeriesForm, ChapterUploadForm
from .models import Page
from django.views.decorators.http import require_http_methods
from django.core.files.uploadedfile import UploadedFile
from django.contrib import messages
from django.http import HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from .models import ModerationLog
from functools import wraps
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from .models import Follow, Rating
from django.db import IntegrityError
from django.views.decorators.http import require_POST
from django.db.models import Avg, Count


def series_list(request):
    # Stories hub: optionally filter by category via ?category=slug
    cat = request.GET.get('category')
    # Also support filtering by content type (e.g. ?content_type=poem)
    content_type = request.GET.get('content_type')
    categories = Category.objects.all()
    qs = Series.objects.all()
    active_category = None
    if cat:
        active_category = get_object_or_404(Category, slug=cat)
        qs = qs.filter(categories=active_category)
    if content_type:
        qs = qs.filter(content_type=content_type)
    qs = qs.annotate(
        reaction_total=Count('reactions', distinct=True),
        comment_total=Count('comments', distinct=True),
    )

    live_activity = []
    recent_comments = SeriesComment.objects.select_related('user', 'series').order_by('-created_at')[:2]
    for c in recent_comments:
        live_activity.append(f"💬 {c.user.get_username()} commented on {c.series.title}")
    top_reactions = SeriesReaction.objects.values('series_id').annotate(total=Count('id')).order_by('-total')[:2]
    if top_reactions:
        series_ids = [row['series_id'] for row in top_reactions]
        series_map = {s.id: s for s in Series.objects.filter(id__in=series_ids)}
        for row in top_reactions:
            s = series_map.get(row['series_id'])
            if s:
                live_activity.append(f"❤️ {row['total']} reactions on {s.title}")

    total_reactions = SeriesReaction.objects.count()
    total_comments = SeriesComment.objects.count()

    continue_series = None
    continue_chapter = None
    continue_series_id = request.session.get('continue_series_id')
    continue_chapter_number = request.session.get('continue_chapter_number')
    if continue_series_id and continue_chapter_number:
        try:
            continue_series = Series.objects.get(id=continue_series_id)
            continue_chapter = Chapter.objects.get(series=continue_series, number=continue_chapter_number)
        except Exception:
            continue_series = None
            continue_chapter = None

    return render(request, 'manje/series_list.html', {
        'series_list': qs,
        'categories': categories,
        'active_category': active_category,
        'live_activity': live_activity,
        'total_reactions': total_reactions,
        'total_comments': total_comments,
        'continue_series': continue_series,
        'continue_chapter': continue_chapter,
    })


def _get_reaction_counts_for_series(series_id):
    base = {
        SeriesReaction.REACTION_LIKE: 0,
        SeriesReaction.REACTION_CRY: 0,
        SeriesReaction.REACTION_ANGRY: 0,
        SeriesReaction.REACTION_SHIP: 0,
    }
    counts = SeriesReaction.objects.filter(series_id=series_id).values('reaction').annotate(total=Count('id'))
    for row in counts:
        base[row['reaction']] = row['total']
    return base


def about(request):
    """About Manje page"""
    return render(request, 'manje/about.html')


def contact(request):
    """Contact page for Manje. Keeps the same styling as About page but
    presents contact details for Kimberly Ngidi. Uses tel: and mailto: links
    so users can call or email directly from the page.
    """
    contact_info = {
        'name': 'Kimberly Ngidi',
        'phone': '0621663599',
        'alt_phone': '0761467595',
        'personal_email': 'kim30.peterson@gmail.com',
        'student_email': '202219799@spu.ac.za',
    }
    return render(request, 'manje/contact.html', {'contact': contact_info})


def reader_home(request):
    """Reader landing page: shows series with a Read CTA that opens latest chapter."""
    series_qs = Series.objects.all()
    reaction_map = {}
    comment_map = {}
    reaction_rows = SeriesReaction.objects.filter(series__in=series_qs).values('series_id', 'reaction').annotate(total=Count('id'))
    for row in reaction_rows:
        series_id = row['series_id']
        if series_id not in reaction_map:
            reaction_map[series_id] = {
                SeriesReaction.REACTION_LIKE: 0,
                SeriesReaction.REACTION_CRY: 0,
                SeriesReaction.REACTION_ANGRY: 0,
                SeriesReaction.REACTION_SHIP: 0,
            }
        reaction_map[series_id][row['reaction']] = row['total']
    comment_rows = SeriesComment.objects.filter(series__in=series_qs).values('series_id').annotate(total=Count('id'))
    for row in comment_rows:
        comment_map[row['series_id']] = row['total']
    # for each series, find latest chapter number if any
    series_with_latest = []
    for s in series_qs:
        latest = s.chapters.order_by('-number').first()
        series_with_latest.append((
            s,
            latest,
            reaction_map.get(s.id, {
                SeriesReaction.REACTION_LIKE: 0,
                SeriesReaction.REACTION_CRY: 0,
                SeriesReaction.REACTION_ANGRY: 0,
                SeriesReaction.REACTION_SHIP: 0,
            }),
            comment_map.get(s.id, 0),
        ))
    return render(request, 'manje/reader.html', {'series_list': series_with_latest})


def series_detail(request, slug):
    # Allow viewing series without requiring the status to be 'published'
    series = get_object_or_404(Series, slug=slug)
    chapters = series.chapters.filter(is_deleted=False)
    # compute follow/rating context
    is_following = False
    user_rating = None
    try:
        if request.user.is_authenticated:
            is_following = Follow.objects.filter(follower=request.user, author=series.author).exists()
            r = Rating.objects.filter(user=request.user, series=series).first()
            if r:
                user_rating = r.score
    except Exception:
        pass
    avg_rating = getattr(series, 'average_rating', 0)
    reaction_counts = _get_reaction_counts_for_series(series.id)
    comments = SeriesComment.objects.filter(series=series).select_related('user')
    return render(request, 'manje/series_detail.html', {
        'series': series,
        'chapters': chapters,
        'is_following': is_following,
        'user_rating': user_rating,
        'avg_rating': avg_rating,
        'reaction_counts': reaction_counts,
        'comments': comments,
        'comment_count': comments.count(),
    })


@login_required
@require_POST
def follow_toggle(request, slug):
    """Toggle follow/unfollow for the series author."""
    series = get_object_or_404(Series, slug=slug)
    author = series.author
    user = request.user
    if author == user:
        messages.error(request, "You cannot follow yourself.")
        return redirect('manje:series_detail', slug=slug)
    # Toggle
    existing = Follow.objects.filter(follower=user, author=author).first()
    if existing:
        existing.delete()
        try:
            profile = getattr(author, 'userprofile', None)
            if profile and profile.followers_count and profile.followers_count > 0:
                profile.followers_count -= 1
                profile.save()
        except Exception:
            pass
        messages.success(request, f'Unfollowed {author.get_username()}')
    else:
        try:
            Follow.objects.create(follower=user, author=author)
            try:
                profile = getattr(author, 'userprofile', None)
                if profile:
                    profile.followers_count = (profile.followers_count or 0) + 1
                    profile.save()
            except Exception:
                pass
            messages.success(request, f'Now following {author.get_username()}')
        except IntegrityError:
            messages.info(request, 'Already following')
    return redirect('manje:series_detail', slug=slug)


@login_required
@require_POST
def rate_series(request, slug):
    series = get_object_or_404(Series, slug=slug, status=Series.STATUS_PUBLISHED)
    try:
        score = int(request.POST.get('score', 0))
    except (TypeError, ValueError):
        score = 0
    if score < 1 or score > 5:
        messages.error(request, 'Invalid rating')
        return redirect('manje:series_detail', slug=slug)
    Rating.objects.update_or_create(user=request.user, series=series, defaults={'score': score})
    messages.success(request, 'Thanks for your rating!')
    return redirect('manje:series_detail', slug=slug)


@login_required
@require_POST
def react_series(request, slug):
    series = get_object_or_404(Series, slug=slug)
    reaction = request.POST.get('reaction')
    valid = {choice[0] for choice in SeriesReaction.REACTION_CHOICES}
    if reaction not in valid:
        messages.error(request, 'Invalid reaction')
        return redirect('manje:series_detail', slug=slug)
    SeriesReaction.objects.update_or_create(
        series=series,
        user=request.user,
        defaults={'reaction': reaction},
    )
    messages.success(request, 'Reaction saved')
    next_url = request.POST.get('next')
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
    return redirect('manje:series_detail', slug=slug)


@login_required
@require_POST
def comment_series(request, slug):
    series = get_object_or_404(Series, slug=slug)
    body = (request.POST.get('comment') or '').strip()
    if not body:
        messages.error(request, 'Comment cannot be empty')
        next_url = request.POST.get('next')
        if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
            return redirect(next_url)
        return redirect('manje:series_detail', slug=slug)
    SeriesComment.objects.create(series=series, user=request.user, body=body)
    messages.success(request, 'Comment posted')
    next_url = request.POST.get('next')
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
    return redirect('manje:series_detail', slug=slug)


def chapter_reader(request, series_slug, chapter_number):
    series = get_object_or_404(Series, slug=series_slug, status=Series.STATUS_PUBLISHED)
    chapter = get_object_or_404(Chapter, series=series, number=chapter_number, is_deleted=False)
    pages = chapter.pages.all()

    reaction_counts = _get_reaction_counts_for_series(series.id)
    comments = SeriesComment.objects.filter(series=series).select_related('user')

    # next / prev chapter
    next_chapter = series.chapters.filter(number__gt=chapter.number).order_by('number').first()
    prev_chapter = series.chapters.filter(number__lt=chapter.number).order_by('-number').first()

    try:
        request.session['continue_series_id'] = series.id
        request.session['continue_chapter_number'] = chapter.number
        request.session.modified = True
    except Exception:
        pass

    return render(request, 'manje/chapter_reader.html', {
        'series': series,
        'chapter': chapter,
        'pages': pages,
        'next_chapter': next_chapter,
        'prev_chapter': prev_chapter,
        'reaction_counts': reaction_counts,
        'comments': comments,
        'comment_count': comments.count(),
    })


@login_required
@require_http_methods(['GET', 'POST'])
def delete_chapter(request, series_slug, chapter_number):
    """Allow staff or the series author to delete a chapter via the site UI.

    GET: confirmation page. POST: perform deletion.
    """
    series = get_object_or_404(Series, slug=series_slug)
    chapter = get_object_or_404(Chapter, series=series, number=chapter_number)

    # Restrict deletion to superusers only for safety
    if not request.user.is_superuser:
        return HttpResponseForbidden('Only superusers can delete chapters.')

    if request.method == 'POST':
        # soft-delete chapter and its pages
        chapter.is_deleted = True
        chapter.deleted_at = timezone.now()
        chapter.deleted_by = request.user
        chapter.save()
        for p in chapter.pages.all():
            p.is_deleted = True
            p.deleted_at = timezone.now()
            p.deleted_by = request.user
            p.save()

        # log moderation action
        ModerationLog.objects.create(action=ModerationLog.ACTION_DELETE, target_type='chapter', target_id=chapter.id, summary=f'Chapter {chapter.number} of series {series.slug}', user=request.user)

        messages.success(request, f'Chapter {chapter_number} soft-deleted.')
        return redirect('manje:series_detail', slug=series.slug)

    return render(request, 'manje/chapter_confirm_delete.html', {'series': series, 'chapter': chapter})


@login_required
@require_http_methods(['POST', 'GET'])
def restore_chapter(request, series_slug, chapter_number):
    """Superuser-only: restore a previously soft-deleted chapter."""
    if not request.user.is_superuser:
        return HttpResponseForbidden('Only superusers can restore chapters.')
    series = get_object_or_404(Series, slug=series_slug)
    chapter = get_object_or_404(Chapter, series=series, number=chapter_number)
    if request.method == 'POST':
        chapter.is_deleted = False
        chapter.deleted_at = None
        chapter.deleted_by = None
        chapter.save()
        for p in chapter.pages.all():
            p.is_deleted = False
            p.deleted_at = None
            p.deleted_by = None
            p.save()
        ModerationLog.objects.create(action=ModerationLog.ACTION_RESTORE, target_type='chapter', target_id=chapter.id, summary=f'Restored chapter {chapter.number} of series {series.slug}', user=request.user)
        messages.success(request, f'Chapter {chapter.number} restored.')
        return redirect('manje:series_detail', slug=series.slug)
    return render(request, 'manje/chapter_confirm_restore.html', {'series': series, 'chapter': chapter})


def create_sample(request):
    """Create a small sample series so the site isn't empty (local dev only).

    This creates a user 'aran' (if missing), a Series and a Chapter so the listing shows content.
    """
    # Find or create author 'aran'
    author, created = User.objects.get_or_create(username='aran')
    if created:
        # set unusable password — this user is for display only
        author.set_unusable_password()
        author.save()

    # Create sample series if none exists
    if not Series.objects.filter(author=author, title__icontains='Sample').exists():
        s = Series.objects.create(title='Sample Manje by Aran', description='A quick sample series created for demo.', author=author, status=Series.STATUS_PUBLISHED)
        Chapter.objects.create(series=s, title='Chapter 1', number=1)

    return redirect('manje:series_list')


def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            # log the user in
            username = form.cleaned_data.get('username')
            raw_password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=raw_password)
            if user:
                login(request, user)
            return redirect('manje:series_list')
    else:
        form = RegisterForm()
    return render(request, 'registration/register.html', {'form': form})


# --- Role-based helpers -------------------------------------------------
def creator_required(view_func):
    """Decorator to require that the logged-in user is a Creator.

    We keep checks server-side here (do not rely on templates alone). If the
    user is not a creator, raise PermissionDenied (HTTP 403).
    """
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        # Allow superusers for convenience
        if not request.user.is_authenticated:
            from django.contrib.auth.views import redirect_to_login
            return redirect_to_login(request.get_full_path())
        try:
            if getattr(request.user, 'userprofile', None) and request.user.userprofile.role == request.user.userprofile.ROLE_CREATOR:
                return view_func(request, *args, **kwargs)
        except Exception:
            # If anything goes wrong checking profile, deny access
            raise PermissionDenied('Creators only')
        # Not a creator
        raise PermissionDenied('Creators only')
    return _wrapped


# --- Registration helpers: separate flows for reader and creator ----------
def _register_with_role(request, role):
    """Shared registration logic. 'role' should be 'reader' or 'creator'.

    We keep the existing RegisterForm (SimpleRegisterForm) and then set the
    profile.role after the user object is created. This avoids changing the
    User model or the form shape in a way that would break existing code.
    """
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Ensure profile exists and set role explicitly
            profile = getattr(user, 'userprofile', None)
            if profile is None:
                # Defensive: create profile if signal didn't run for some reason
                from .models import UserProfile
                profile = UserProfile.objects.create(user=user)
            profile.role = role
            profile.save()

            # Log the user in
            username = form.cleaned_data.get('username')
            raw_password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=raw_password)
            if user:
                login(request, user)
            return redirect('manje:series_list')
    else:
        form = RegisterForm()
    return render(request, 'registration/register.html', {'form': form, 'selected_role': role})


def register_reader(request):
    """Register flow for readers (UI: 'Join as Reader' button)."""
    return _register_with_role(request, 'reader')


def register_creator(request):
    """Register flow for creators (UI: 'Join as Creator' button)."""
    return _register_with_role(request, 'creator')


class CustomLoginView(LoginView):
    template_name = 'registration/login.html'

    def get_success_url(self):
        # honor ?next= first
        next_url = self.get_redirect_url()
        if next_url:
            return next_url
        user = self.request.user
        # Send creators to creator dashboard, others to series list
        try:
            profile = getattr(user, 'userprofile', None)
            if profile and profile.role == profile.ROLE_CREATOR:
                from django.urls import reverse
                return reverse('manje:creator_dashboard')
        except Exception:
            pass
        from django.urls import reverse
        return reverse('manje:series_list')


@login_required
@creator_required
def creator_dashboard(request):
    # show series owned by this user
    # Protect the dashboard with creator_required decorator in urls; still
    # ensure only creators see their creator content here.
    profile = getattr(request.user, 'userprofile', None)
    qs = Series.objects.filter(author=request.user)
    drafts = qs.filter(status=Series.STATUS_DRAFT)
    published = qs.filter(status=Series.STATUS_PUBLISHED)
    poems_count = published.filter(content_type=Series.CONTENT_POEM).count()
    books_count = published.filter(content_type=Series.CONTENT_BOOK).count()
    stories_count = published.filter(content_type=Series.CONTENT_STORY).count()
    context = {
        'profile': profile,
        'drafts': drafts,
        'published': published,
        'series_list': qs,
        'poems_count': poems_count,
        'books_count': books_count,
        'stories_count': stories_count,
    }
    return render(request, 'manje/creator/dashboard.html', context)


@login_required
@creator_required
@require_http_methods(['GET', 'POST'])
def create_series(request):
    """Allow creators to create Series (Story/Book/Poem) and upload a cover.

    This view accepts file uploads (cover_image) so the template must use
    enctype="multipart/form-data". We do not force immediate publishing but
    for a simpler UX we mark created series as published.
    """
    # Server-side role check
    if not getattr(request.user, 'userprofile', None) or request.user.userprofile.role != request.user.userprofile.ROLE_CREATOR:
        raise PermissionDenied('Creators only')

    if request.method == 'POST':
        form = SeriesForm(request.POST, request.FILES)
        if form.is_valid():
            s = form.save(commit=False)
            s.author = request.user
            s.status = Series.STATUS_PUBLISHED
            # cover_image and content_type come from form.cleaned_data
            s.save()
            return redirect('manje:creator_dashboard')
    else:
        form = SeriesForm()
    return render(request, 'manje/creator/create_series.html', {'form': form})


@login_required
@creator_required
@require_http_methods(['GET', 'POST'])
def create_chapter(request, series_pk):
    series = get_object_or_404(Series, pk=series_pk, author=request.user)
    if request.method == 'POST':
        form = ChapterUploadForm(request.POST, request.FILES)
        if form.is_valid():
            title = form.cleaned_data.get('title')
            number = form.cleaned_data.get('number')
            images = request.FILES.getlist('images')
            chapter = Chapter.objects.create(series=series, title=title or f'Chapter {number}', number=number)
            order = 1
            for f in images:
                # ensure UploadedFile
                if isinstance(f, UploadedFile):
                    Page.objects.create(chapter=chapter, image=f, order=order)
                    order += 1
            return redirect('manje:creator_dashboard')
    else:
        form = ChapterUploadForm()
    return render(request, 'manje/creator/create_chapter.html', {'form': form, 'series': series})


@login_required
@creator_required
@require_http_methods(['GET', 'POST'])
def edit_profile(request):
    from .forms import ProfileForm
    profile = getattr(request.user, 'userprofile', None)
    if profile is None:
        from .models import UserProfile
        profile = UserProfile.objects.create(user=request.user)

    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated')
            return redirect('manje:creator_dashboard')
    else:
        form = ProfileForm(instance=profile)
    return render(request, 'manje/creator/edit_profile.html', {'form': form, 'profile': profile})


@login_required
@creator_required
@require_http_methods(['GET', 'POST'])
def edit_series(request, series_pk):
    s = get_object_or_404(Series, pk=series_pk, author=request.user)
    if request.method == 'POST':
        form = SeriesForm(request.POST, request.FILES, instance=s)
        if form.is_valid():
            form.save()
            messages.success(request, 'Series saved')
            return redirect('manje:creator_dashboard')
    else:
        form = SeriesForm(instance=s)
    return render(request, 'manje/creator/edit_series.html', {'form': form, 'series': s})


@login_required
@creator_required
@require_http_methods(['POST'])
def toggle_publish(request, series_pk):
    s = get_object_or_404(Series, pk=series_pk, author=request.user)
    if s.status == Series.STATUS_PUBLISHED:
        s.status = Series.STATUS_DRAFT
        messages.success(request, f'Series "{s.title}" set to Draft')
    else:
        s.status = Series.STATUS_PUBLISHED
        messages.success(request, f'Series "{s.title}" Published')
    s.save()
    return redirect('manje:creator_dashboard')


@login_required
@creator_required
def preview_series(request, slug):
    # Allow creators to preview their own series even when draft
    series = get_object_or_404(Series, slug=slug, author=request.user)
    chapters = series.chapters.filter(is_deleted=False)
    reaction_counts = _get_reaction_counts_for_series(series.id)
    comments = SeriesComment.objects.filter(series=series).select_related('user')
    return render(request, 'manje/series_detail.html', {
        'series': series,
        'chapters': chapters,
        'preview_mode': True,
        'reaction_counts': reaction_counts,
        'comments': comments,
        'comment_count': comments.count(),
    })
