
from django.urls import path
from .views import (
    show_hello, LinkedInCampaignAPIView, AssetCreateAPIView,
    CampaignScheduleAPIView, ActiveCampaignsAPIView, UserAssetsAPIView, PopularTagsAPIView,
    AssetUsageAPIView, RandomUnusedAssetAPIView, CampaignScheduleCheckAPIView,
    CampaignSchedulesAPIView, CampaignScheduleDetailAPIView
)


urlpatterns = [
    path('', show_hello, name='show_hello'),
    path('api/linkedin-campaign/', LinkedInCampaignAPIView.as_view(), name='linkedin_campaign'),
    path('api/asset-create/', AssetCreateAPIView.as_view(), name='asset_create'),
    path('api/campaign-schedule/', CampaignScheduleAPIView.as_view(), name='campaign_schedule'),
    path('api/active-campaigns/', ActiveCampaignsAPIView.as_view(), name='active_campaigns'),
    path('api/user-assets/', UserAssetsAPIView.as_view(), name='user_assets'),
    path('api/popular-tags/', PopularTagsAPIView.as_view(), name='popular_tags'),
    path('api/asset-usage/', AssetUsageAPIView.as_view(), name='asset_usage'),
    path('api/random-unused-asset/', RandomUnusedAssetAPIView.as_view(), name='random_unused_asset'),
    path('api/campaign-schedule-check/', CampaignScheduleCheckAPIView.as_view(), name='campaign_schedule_check'),
    path('api/campaign-schedules/', CampaignSchedulesAPIView.as_view(), name='campaign_schedules'),
    path('api/campaign-schedule-detail/<int:campaign_id>/', CampaignScheduleDetailAPIView.as_view(), name='campaign_schedule_detail'),
]


