from django.contrib import admin
from .models import Series, Chapter, Page, Category, ModerationLog


class PageInline(admin.TabularInline):
    model = Page
    extra = 1
    fields = ('order', 'image')


class ChapterInline(admin.TabularInline):
    model = Chapter
    extra = 0
    fields = ('number', 'title')


@admin.register(Series)
class SeriesAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'status', 'created_at')
    prepopulated_fields = { 'slug': ('title',) }
    inlines = [ChapterInline]
    filter_horizontal = ('categories',)
    list_filter = ('status', 'author', 'categories')


@admin.register(Chapter)
class ChapterAdmin(admin.ModelAdmin):
    list_display = ('series', 'number', 'title', 'created_at')
    inlines = [PageInline]
    ordering = ('series', 'number')


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    list_display = ('chapter', 'order')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(ModerationLog)
class ModerationLogAdmin(admin.ModelAdmin):
    list_display = ('action', 'target_type', 'target_id', 'user', 'timestamp')
    list_filter = ('action', 'target_type', 'user')
    readonly_fields = ('action', 'target_type', 'target_id', 'summary', 'user', 'timestamp')
