from rest_framework import serializers
from .models import User, Tag, Asset, Campaign, GeneratedContent

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'is_verified', 'is_staff', 'is_active']

class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ['id', 'name']

class AssetSerializer(serializers.ModelSerializer):
    tags = serializers.PrimaryKeyRelatedField(many=True, queryset=Tag.objects.all())
    class Meta:
        model = Asset
        fields = [
            'id', 'user', 'video', 'prompt', 'text', 'photo', 'tags', 'uploaded_at',
            'is_used_by_ai', 'used_at', 'usage_count'
        ]

class CampaignSerializer(serializers.ModelSerializer):
    tags = serializers.PrimaryKeyRelatedField(many=True, queryset=Tag.objects.all())
    library = AssetSerializer(many=True, read_only=True)
    class Meta:
        model = Campaign
        fields = [
            'id', 'user', 'tags', 'scheduled_time', 'platforms', 'status', 'library',
            'start_date', 'end_date', 'posting_frequency', 'custom_interval_days'
        ]

class GeneratedContentSerializer(serializers.ModelSerializer):
    class Meta:
        model = GeneratedContent
        fields = ['id', 'campaign', 'platform', 'content', 'image', 'created_at'] 