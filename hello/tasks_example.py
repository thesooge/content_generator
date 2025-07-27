"""
Example of how to use controllers in Celery Beat tasks
This file is for reference only - not meant to be imported
"""

from django.utils import timezone
from .controllers import (
    CampaignController, AssetController, 
    GeneratedContentController, TagController
)

# Initialize controllers
campaign_controller = CampaignController()
asset_controller = AssetController()
generated_content_controller = GeneratedContentController()
tag_controller = TagController()


def example_celery_task():
    """
    Example task that could be scheduled with Celery Beat
    """
    try:
        # Get campaigns that are due for posting
        due_campaigns = campaign_controller.get_campaigns_due_for_posting()
        
        print(f"Found {len(due_campaigns)} campaigns due for posting")
        
        for campaign_data in due_campaigns:
            campaign_id = campaign_data['id']
            user_id = campaign_data['user']
            
            # Double-check if it's really time to post
            if not campaign_controller.is_time_to_post(campaign_id):
                print(f"Campaign {campaign_id} is not actually due for posting")
                continue
            
            # Get detailed schedule info
            schedule = campaign_controller.get_campaign_posting_schedule(campaign_id)
            print(f"Processing campaign {campaign_id}: {schedule['campaign_name']}")
            
            # Get a random UNUSED asset for this campaign (prefer unused assets)
            asset = asset_controller.get_random_unused_asset(user_id)
            
            # If no unused assets, fall back to any random asset
            if not asset:
                asset = asset_controller.get_random_asset(user_id)
            
            if asset:
                # Generate content for the asset (this will automatically mark it as used)
                generated_content = generated_content_controller.generate_linkedin_content(
                    asset_id=asset['id'],
                    campaign_id=campaign_id
                )
                
                # Here you would post to LinkedIn using the generated content
                # linkedin_client.post(generated_content['content'])
                
                # Mark campaign as posted
                campaign_controller.mark_as_posted(campaign_id)
                
                print(f"✅ Posted content for campaign {campaign_id} using asset {asset['id']}")
                print(f"   Next post in: {campaign_controller.get_days_until_next_post(campaign_id)} days")
            else:
                print(f"❌ No assets available for campaign {campaign_id}")
                
    except Exception as e:
        print(f"Error in scheduled task: {e}")


def example_schedule_check_task():
    """
    Example task to check posting schedules without actually posting
    """
    try:
        # Get all campaign schedules
        all_schedules = campaign_controller.get_all_campaign_schedules()
        
        print("=== Campaign Posting Schedule Report ===")
        
        for schedule in all_schedules:
            campaign_id = schedule['campaign_id']
            campaign_name = schedule['campaign_name']
            is_due = schedule['is_due_for_posting']
            days_until = schedule['days_until_next_post']
            frequency = schedule['posting_frequency']
            
            status_icon = "🟢" if is_due else "🟡"
            print(f"{status_icon} {campaign_name} (ID: {campaign_id})")
            print(f"   Frequency: {frequency}")
            print(f"   Due for posting: {'Yes' if is_due else 'No'}")
            
            if days_until is not None:
                if days_until == 0:
                    print(f"   Next post: Today!")
                else:
                    print(f"   Next post: In {days_until} days")
            else:
                print(f"   Next post: Not scheduled")
            
            if schedule['last_post_date']:
                print(f"   Last post: {schedule['last_post_date'].strftime('%Y-%m-%d %H:%M')}")
            else:
                print(f"   Last post: Never")
            
            print()
        
        # Summary
        due_count = sum(1 for s in all_schedules if s['is_due_for_posting'])
        total_count = len(all_schedules)
        print(f"Summary: {due_count}/{total_count} campaigns due for posting")
        
    except Exception as e:
        print(f"Error in schedule check task: {e}")


def example_asset_usage_analytics_task():
    """
    Example task for asset usage analytics
    """
    try:
        # Get asset usage statistics
        stats = asset_controller.get_asset_usage_stats()
        
        print(f"Asset Usage Analytics:")
        print(f"Total assets: {stats['total_assets']}")
        print(f"Used assets: {stats['used_assets']}")
        print(f"Unused assets: {stats['unused_assets']}")
        print(f"Usage percentage: {stats['usage_percentage']:.1f}%")
        print(f"Total usage count: {stats['total_usage_count']}")
        
        # Get most used assets
        most_used = asset_controller.get_most_used_assets(limit=5)
        print(f"Most used assets: {[asset['id'] for asset in most_used]}")
        
        # Get unused assets that might need attention
        unused_assets = asset_controller.get_unused_assets()
        if unused_assets:
            print(f"Unused assets that could be used: {len(unused_assets)}")
        
    except Exception as e:
        print(f"Error in analytics task: {e}")


def example_daily_task():
    """
    Example daily task that processes all active campaigns
    """
    try:
        # Get all active campaigns
        active_campaigns = campaign_controller.get_active_campaigns()
        
        for campaign_data in active_campaigns:
            campaign_id = campaign_data['id']
            
            # Check if it's time to post based on frequency
            next_post_date = campaign_controller.get_next_post_date(campaign_id)
            
            if next_post_date and next_post_date.date() <= timezone.now().date():
                # Time to post - generate and post content
                example_celery_task()
                
    except Exception as e:
        print(f"Error in daily task: {e}")


def example_weekly_analytics_task():
    """
    Example weekly task for analytics
    """
    try:
        # Get popular tags for the week
        popular_tags = tag_controller.get_popular_tags(limit=20)
        
        # Get campaigns by status
        pending_campaigns = campaign_controller.get_campaigns_by_status('pending')
        posted_campaigns = campaign_controller.get_campaigns_by_status('posted')
        
        # Generate analytics report
        analytics = {
            'popular_tags': popular_tags,
            'pending_campaigns_count': len(pending_campaigns),
            'posted_campaigns_count': len(posted_campaigns),
            'total_campaigns': len(pending_campaigns) + len(posted_campaigns)
        }
        
        # Here you would save analytics or send email report
        print(f"Weekly analytics: {analytics}")
        
    except Exception as e:
        print(f"Error in analytics task: {e}")


# Example Celery Beat schedule configuration:
"""
CELERY_BEAT_SCHEDULE = {
    'check-campaigns-every-hour': {
        'task': 'hello.tasks.check_campaigns',
        'schedule': crontab(minute=0),  # Every hour
    },
    'check-campaigns-every-15-minutes': {
        'task': 'hello.tasks.check_campaigns',
        'schedule': crontab(minute='*/15'),  # Every 15 minutes
    },
    'daily-schedule-report': {
        'task': 'hello.tasks.daily_schedule_report',
        'schedule': crontab(hour=6, minute=0),  # Daily at 6 AM
    },
    'weekly-analytics': {
        'task': 'hello.tasks.weekly_analytics',
        'schedule': crontab(day_of_week=1, hour=8, minute=0),  # Monday at 8 AM
    },
    'asset-usage-analytics': {
        'task': 'hello.tasks.asset_usage_analytics',
        'schedule': crontab(hour=2, minute=0),  # Daily at 2 AM
    },
}
""" 