from django.contrib import admin

from .models import CandidateLink, Concern, GuideCharacter, KnowledgeSnippet, Resource


@admin.register(Concern)
class ConcernAdmin(admin.ModelAdmin):
    list_display = ("question", "icon", "order", "is_published")
    list_editable = ("icon", "order", "is_published")
    prepopulated_fields = {"slug": ("question",)}
    filter_horizontal = ("resources",)


@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ("title", "organisation", "format_note", "show_on_next_steps", "is_published", "order")
    list_editable = ("show_on_next_steps", "is_published", "order")


@admin.register(KnowledgeSnippet)
class KnowledgeSnippetAdmin(admin.ModelAdmin):
    list_display = ("title", "topic", "is_published")
    list_filter = ("topic", "is_published")
    search_fields = ("title", "body")


@admin.register(GuideCharacter)
class GuideCharacterAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_default", "order")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(CandidateLink)
class CandidateLinkAdmin(admin.ModelAdmin):
    list_display = ("slug", "guide", "owner", "open_count", "created_at")
    readonly_fields = ("open_count", "created_at")
