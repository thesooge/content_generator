from django.contrib import admin
from .models import User, Tag, Asset, Campaign, GeneratedContent

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('username', 'email', 'is_verified', 'is_staff', 'is_active')
    search_fields = ('username', 'email')
    list_filter = ('is_verified', 'is_staff', 'is_active')

@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)

@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ('user', 'get_asset_types', 'is_used_by_ai', 'usage_count', 'used_at', 'uploaded_at')
    list_filter = ('uploaded_at', 'tags', 'is_used_by_ai', 'usage_count')
    search_fields = ('user__username', 'text', 'prompt')
    filter_horizontal = ('tags',)
    readonly_fields = ('usage_count', 'used_at')
    
    def get_asset_types(self, obj):
        types = []
        if obj.video:
            types.append('video')
        if obj.photo:
            types.append('photo')
        if obj.text:
            types.append('text')
        if obj.prompt:
            types.append('prompt')
        return ', '.join(types) if types else 'empty'
    get_asset_types.short_description = 'Asset Types'

@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = ('user', 'scheduled_time', 'start_date', 'end_date', 'posting_frequency', 'status')
    list_filter = ('status', 'scheduled_time', 'posting_frequency', 'start_date', 'end_date')
    search_fields = ('user__username',)
    filter_horizontal = ('tags', 'library')
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'status', 'scheduled_time')
        }),
        ('Campaign Schedule', {
            'fields': ('start_date', 'end_date', 'posting_frequency', 'custom_interval_days')
        }),
        ('Content & Platforms', {
            'fields': ('platforms', 'tags', 'library')
        }),
    )

@admin.register(GeneratedContent)
class GeneratedContentAdmin(admin.ModelAdmin):
    list_display = ('campaign', 'platform', 'created_at')
    list_filter = ('platform', 'created_at')
    search_fields = ('platform', 'content')
