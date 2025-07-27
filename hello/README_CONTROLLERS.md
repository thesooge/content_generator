# Controllers Documentation

This document explains how to use the controller classes in the Django project for modular and reusable business logic.

## Overview

Controllers provide a clean separation between business logic and views. They handle all model operations and can be easily reused across views, Celery tasks, and other parts of the application.

## Available Controllers

### 1. BaseController
Base class with common CRUD operations:
- `get_all(**filters)` - Get all objects with optional filters
- `get_by_id(obj_id)` - Get object by ID
- `create(data)` - Create new object
- `update(obj_id, data)` - Update existing object
- `delete(obj_id)` - Delete object by ID
- `exists(obj_id)` - Check if object exists

### 2. UserController
Handles user-related operations:
- `get_by_username(username)` - Get user by username
- `get_by_email(email)` - Get user by email
- `verify_user(user_id)` - Mark user as verified
- `get_verified_users()` - Get all verified users
- `get_active_users()` - Get all active users

### 3. TagController
Handles tag-related operations:
- `get_or_create(name)` - Get existing tag or create new one
- `get_by_name(name)` - Get tag by name
- `create_multiple(names)` - Create multiple tags
- `get_popular_tags(limit)` - Get most used tags

### 4. AssetController
Handles asset-related operations:
- `get_by_user(user_id)` - Get all assets for a user
- `get_by_type(asset_type)` - Get assets by type (video, photo, text, prompt)
- `get_ready_assets(user_id)` - Get assets with content
- `get_random_asset(user_id)` - Get a random ready asset
- `add_tags(asset_id, tag_ids)` - Add tags to asset
- `remove_tags(asset_id, tag_ids)` - Remove tags from asset
- `get_assets_with_tags(tag_ids)` - Get assets with specific tags
- `mark_as_used_by_ai(asset_id)` - Mark asset as used by AI and increment usage count
- `get_unused_assets(user_id)` - Get assets that haven't been used by AI yet
- `get_used_assets(user_id)` - Get assets that have been used by AI
- `get_random_unused_asset(user_id)` - Get a random asset that hasn't been used by AI
- `get_assets_by_usage_count(min_count, user_id)` - Get assets with minimum usage count
- `get_most_used_assets(limit, user_id)` - Get most frequently used assets
- `get_asset_usage_stats(user_id)` - Get usage statistics for assets
- `reset_asset_usage(asset_id)` - Reset asset usage tracking (for testing)

### 5. CampaignController
Handles campaign-related operations:
- `get_by_user(user_id)` - Get all campaigns for a user
- `get_active_campaigns()` - Get currently active campaigns
- `get_campaigns_by_status(status)` - Get campaigns by status
- `get_campaigns_by_frequency(frequency)` - Get campaigns by posting frequency
- `create_campaign_with_assets(user_id, asset_ids, tag_ids, **campaign_data)` - Create campaign with assets and tags
- `schedule_campaign(campaign_id, start_date, end_date, posting_frequency, custom_interval_days)` - Schedule a campaign
- `get_next_post_date(campaign_id)` - Calculate next post date
- `mark_as_posted(campaign_id)` - Mark campaign as posted
- `get_campaigns_due_for_posting()` - Get campaigns due for posting (for Celery Beat)
- `is_time_to_post(campaign_id)` - Check if it's time to post for a campaign
- `get_last_post_date(campaign_id)` - Get the date of the last post
- `calculate_next_post_date(last_post_date, posting_frequency, custom_interval_days)` - Calculate next post date
- `get_days_until_next_post(campaign_id)` - Get days until next post is due
- `get_campaign_posting_schedule(campaign_id)` - Get detailed posting schedule
- `get_all_campaign_schedules(user_id)` - Get schedules for all campaigns

### 6. GeneratedContentController
Handles generated content operations:
- `get_by_campaign(campaign_id)` - Get content for a campaign
- `get_by_platform(platform)` - Get content by platform
- `generate_linkedin_content(asset_id, campaign_id)` - Generate LinkedIn content using OpenAI
- `generate_content_for_campaign(campaign_id)` - Generate content for all assets in a campaign

## New API Endpoints

### Asset Usage Tracking
- `GET /api/asset-usage/?type=stats` - Get asset usage statistics
- `GET /api/asset-usage/?type=unused` - Get unused assets
- `GET /api/asset-usage/?type=used` - Get used assets
- `GET /api/asset-usage/?type=most_used&limit=10` - Get most used assets
- `POST /api/asset-usage/` - Mark asset as used by AI
- `GET /api/random-unused-asset/` - Get a random unused asset

### Campaign Posting Schedule
- `GET /api/campaign-schedule-check/` - Check if campaigns are due for posting
- `GET /api/campaign-schedule-check/?campaign_id=123` - Check specific campaign
- `GET /api/campaign-schedules/` - Get all user's campaign schedules
- `GET /api/campaign-schedule-detail/123/` - Get detailed schedule for specific campaign

## Usage Examples

### In Views
```python
from .controllers import CampaignController, AssetController

# Initialize controllers
campaign_controller = CampaignController()
asset_controller = AssetController()

# Use in view
def my_view(request):
    # Get active campaigns
    active_campaigns = campaign_controller.get_active_campaigns()
    
    # Get user's assets
    user_assets = asset_controller.get_by_user(request.user.id)
    
    return Response({
        'campaigns': active_campaigns,
        'assets': user_assets
    })
```

### In Celery Tasks
```python
from .controllers import CampaignController, GeneratedContentController, AssetController

def scheduled_task():
    campaign_controller = CampaignController()
    content_controller = GeneratedContentController()
    asset_controller = AssetController()
    
    # Get campaigns due for posting
    due_campaigns = campaign_controller.get_campaigns_due_for_posting()
    
    for campaign in due_campaigns:
        # Prefer unused assets first
        asset = asset_controller.get_random_unused_asset(campaign['user'])
        if not asset:
            asset = asset_controller.get_random_asset(campaign['user'])
        
        if asset:
            # Generate and post content (automatically marks asset as used)
            content = content_controller.generate_linkedin_content(
                asset_id=asset['id'],
                campaign_id=campaign['id']
            )
            # Post to social media...
            campaign_controller.mark_as_posted(campaign['id'])

def asset_analytics_task():
    asset_controller = AssetController()
    
    # Get usage statistics
    stats = asset_controller.get_asset_usage_stats()
    print(f"Usage percentage: {stats['usage_percentage']:.1f}%")
    
    # Get unused assets that need attention
    unused = asset_controller.get_unused_assets()
    if unused:
        print(f"Warning: {len(unused)} unused assets")

def posting_schedule_task():
    campaign_controller = CampaignController()
    
    # Check which campaigns are due for posting
    due_campaigns = campaign_controller.get_campaigns_due_for_posting()
    
    for campaign in due_campaigns:
        campaign_id = campaign['id']
        
        # Double-check if it's really time to post
        if campaign_controller.is_time_to_post(campaign_id):
            days_until = campaign_controller.get_days_until_next_post(campaign_id)
            print(f"Campaign {campaign_id} is due for posting (next in {days_until} days)")
            
            # Process the campaign...
        else:
            print(f"Campaign {campaign_id} is not due yet")

### In Management Commands
```python
from django.core.management.base import BaseCommand
from hello.controllers import TagController, AssetController

class Command(BaseCommand):
    def handle(self, *args, **options):
        tag_controller = TagController()
        asset_controller = AssetController()
        
        # Get popular tags
        popular_tags = tag_controller.get_popular_tags(limit=10)
        
        # Get assets with those tags
        for tag in popular_tags:
            assets = asset_controller.get_assets_with_tags([tag['id']])
            print(f"Tag {tag['name']}: {len(assets)} assets")
```

## Benefits

1. **Reusability**: Controllers can be used anywhere in the application
2. **Testability**: Business logic is separated and easy to test
3. **Maintainability**: Changes to business logic only need to be made in one place
4. **Consistency**: All operations follow the same patterns
5. **Type Safety**: Controllers use proper typing for better IDE support

## Error Handling

Controllers use Django's built-in exception handling:
- `ValidationError` for invalid data
- `ObjectDoesNotExist` for missing objects
- Custom exceptions for business logic errors

All methods return consistent data structures or raise appropriate exceptions. 