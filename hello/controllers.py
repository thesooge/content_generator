from django.db import transaction, models
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError, ObjectDoesNotExist
from typing import List, Dict, Any, Optional, Union
import random
import os
import openai
from datetime import datetime, timedelta

from .models import User, Tag, Asset, Campaign, GeneratedContent
from .serializers import (
    UserSerializer, TagSerializer, AssetSerializer, 
    CampaignSerializer, GeneratedContentSerializer
)


class BaseController:
    """Base controller with common CRUD operations"""
    
    def __init__(self, model_class, serializer_class):
        self.model = model_class
        self.serializer = serializer_class
    
    def get_all(self, **filters) -> List[Dict[str, Any]]:
        """Get all objects with optional filters"""
        queryset = self.model.objects.filter(**filters)
        serializer = self.serializer(queryset, many=True)
        return serializer.data
    
    def get_by_id(self, obj_id: int) -> Optional[Dict[str, Any]]:
        """Get object by ID"""
        try:
            obj = self.model.objects.get(id=obj_id)
            serializer = self.serializer(obj)
            return serializer.data
        except ObjectDoesNotExist:
            return None
    
    def create(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create new object"""
        serializer = self.serializer(data=data)
        if serializer.is_valid():
            obj = serializer.save()
            return serializer.data
        raise ValidationError(serializer.errors)
    
    def update(self, obj_id: int, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update existing object"""
        try:
            obj = self.model.objects.get(id=obj_id)
            serializer = self.serializer(obj, data=data, partial=True)
            if serializer.is_valid():
                obj = serializer.save()
                return serializer.data
            raise ValidationError(serializer.errors)
        except ObjectDoesNotExist:
            return None
    
    def delete(self, obj_id: int) -> bool:
        """Delete object by ID"""
        try:
            obj = self.model.objects.get(id=obj_id)
            obj.delete()
            return True
        except ObjectDoesNotExist:
            return False
    
    def exists(self, obj_id: int) -> bool:
        """Check if object exists"""
        return self.model.objects.filter(id=obj_id).exists()


class UserController(BaseController):
    """Controller for User model operations"""
    
    def __init__(self):
        super().__init__(User, UserSerializer)
    
    def get_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Get user by username"""
        try:
            user = User.objects.get(username=username)
            serializer = self.serializer(user)
            return serializer.data
        except ObjectDoesNotExist:
            return None
    
    def get_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Get user by email"""
        try:
            user = User.objects.get(email=email)
            serializer = self.serializer(user)
            return serializer.data
        except ObjectDoesNotExist:
            return None
    
    def verify_user(self, user_id: int) -> bool:
        """Mark user as verified"""
        try:
            user = User.objects.get(id=user_id)
            user.is_verified = True
            user.save()
            return True
        except ObjectDoesNotExist:
            return False
    
    def get_verified_users(self) -> List[Dict[str, Any]]:
        """Get all verified users"""
        return self.get_all(is_verified=True)
    
    def get_active_users(self) -> List[Dict[str, Any]]:
        """Get all active users"""
        return self.get_all(is_active=True)


class TagController(BaseController):
    """Controller for Tag model operations"""
    
    def __init__(self):
        super().__init__(Tag, TagSerializer)
    
    def get_or_create(self, name: str) -> Dict[str, Any]:
        """Get existing tag or create new one"""
        tag, created = Tag.objects.get_or_create(name=name.lower())
        serializer = self.serializer(tag)
        return serializer.data
    
    def get_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """Get tag by name"""
        try:
            tag = Tag.objects.get(name=name.lower())
            serializer = self.serializer(tag)
            return serializer.data
        except ObjectDoesNotExist:
            return None
    
    def create_multiple(self, names: List[str]) -> List[Dict[str, Any]]:
        """Create multiple tags"""
        tags = []
        for name in names:
            tag_data = self.get_or_create(name)
            tags.append(tag_data)
        return tags
    
    def get_popular_tags(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get most used tags"""
        tags = Tag.objects.annotate(
            asset_count=models.Count('assets'),
            campaign_count=models.Count('campaigns')
        ).order_by('-asset_count', '-campaign_count')[:limit]
        serializer = self.serializer(tags, many=True)
        return serializer.data


class AssetController(BaseController):
    """Controller for Asset model operations"""
    
    def __init__(self):
        super().__init__(Asset, AssetSerializer)
    
    def get_by_user(self, user_id: int) -> List[Dict[str, Any]]:
        """Get all assets for a specific user"""
        return self.get_all(user_id=user_id)
    
    def get_by_type(self, asset_type: str) -> List[Dict[str, Any]]:
        """Get assets by type (video, photo, text, prompt)"""
        filters = {f"{asset_type}__isnull": False}
        return self.get_all(**filters)
    
    def get_ready_assets(self, user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get assets that have content (video, photo, or text)"""
        queryset = Asset.objects.filter(
            models.Q(video__isnull=False) | 
            models.Q(photo__isnull=False) | 
            models.Q(text__isnull=False)
        )
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        serializer = self.serializer(queryset, many=True)
        return serializer.data
    
    def get_random_asset(self, user_id: Optional[int] = None) -> Optional[Dict[str, Any]]:
        """Get a random ready asset"""
        ready_assets = self.get_ready_assets(user_id)
        if ready_assets:
            return random.choice(ready_assets)
        return None
    
    def add_tags(self, asset_id: int, tag_ids: List[int]) -> bool:
        """Add tags to asset"""
        try:
            asset = Asset.objects.get(id=asset_id)
            asset.tags.add(*tag_ids)
            return True
        except ObjectDoesNotExist:
            return False
    
    def remove_tags(self, asset_id: int, tag_ids: List[int]) -> bool:
        """Remove tags from asset"""
        try:
            asset = Asset.objects.get(id=asset_id)
            asset.tags.remove(*tag_ids)
            return True
        except ObjectDoesNotExist:
            return False
    
    def get_assets_with_tags(self, tag_ids: List[int]) -> List[Dict[str, Any]]:
        """Get assets that have specific tags"""
        queryset = Asset.objects.filter(tags__id__in=tag_ids).distinct()
        serializer = self.serializer(queryset, many=True)
        return serializer.data
    
    def mark_as_used_by_ai(self, asset_id: int) -> bool:
        """Mark asset as used by AI and increment usage count"""
        try:
            asset = Asset.objects.get(id=asset_id)
            asset.is_used_by_ai = True
            asset.used_at = timezone.now()
            asset.usage_count += 1
            asset.save()
            return True
        except ObjectDoesNotExist:
            return False
    
    def get_unused_assets(self, user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get assets that haven't been used by AI yet"""
        filters = {'is_used_by_ai': False}
        if user_id:
            filters['user_id'] = user_id
        return self.get_all(**filters)
    
    def get_used_assets(self, user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get assets that have been used by AI"""
        filters = {'is_used_by_ai': True}
        if user_id:
            filters['user_id'] = user_id
        return self.get_all(**filters)
    
    def get_assets_by_usage_count(self, min_count: int = 0, user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get assets with minimum usage count"""
        queryset = Asset.objects.filter(usage_count__gte=min_count)
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        serializer = self.serializer(queryset, many=True)
        return serializer.data
    
    def get_most_used_assets(self, limit: int = 10, user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get most frequently used assets"""
        queryset = Asset.objects.order_by('-usage_count')
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        queryset = queryset[:limit]
        serializer = self.serializer(queryset, many=True)
        return serializer.data
    
    def get_random_unused_asset(self, user_id: Optional[int] = None) -> Optional[Dict[str, Any]]:
        """Get a random asset that hasn't been used by AI yet"""
        unused_assets = self.get_unused_assets(user_id)
        if unused_assets:
            return random.choice(unused_assets)
        return None
    
    def reset_asset_usage(self, asset_id: int) -> bool:
        """Reset asset usage tracking (for testing or manual reset)"""
        try:
            asset = Asset.objects.get(id=asset_id)
            asset.is_used_by_ai = False
            asset.used_at = None
            asset.usage_count = 0
            asset.save()
            return True
        except ObjectDoesNotExist:
            return False
    
    def get_asset_usage_stats(self, user_id: Optional[int] = None) -> Dict[str, Any]:
        """Get usage statistics for assets"""
        queryset = Asset.objects.all()
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        
        total_assets = queryset.count()
        used_assets = queryset.filter(is_used_by_ai=True).count()
        unused_assets = total_assets - used_assets
        total_usage = queryset.aggregate(total=models.Sum('usage_count'))['total'] or 0
        
        return {
            'total_assets': total_assets,
            'used_assets': used_assets,
            'unused_assets': unused_assets,
            'total_usage_count': total_usage,
            'usage_percentage': (used_assets / total_assets * 100) if total_assets > 0 else 0
        }


class CampaignController(BaseController):
    """Controller for Campaign model operations"""
    
    def __init__(self):
        super().__init__(Campaign, CampaignSerializer)
    
    def get_by_user(self, user_id: int) -> List[Dict[str, Any]]:
        """Get all campaigns for a specific user"""
        return self.get_all(user_id=user_id)
    
    def get_active_campaigns(self) -> List[Dict[str, Any]]:
        """Get campaigns that are currently active (within date range)"""
        today = timezone.now().date()
        campaigns = Campaign.objects.filter(
            start_date__lte=today,
            end_date__gte=today,
            status='pending'
        )
        serializer = self.serializer(campaigns, many=True)
        return serializer.data
    
    def get_campaigns_by_status(self, status: str) -> List[Dict[str, Any]]:
        """Get campaigns by status"""
        return self.get_all(status=status)
    
    def get_campaigns_by_frequency(self, frequency: str) -> List[Dict[str, Any]]:
        """Get campaigns by posting frequency"""
        return self.get_all(posting_frequency=frequency)
    
    def create_campaign_with_assets(
        self, 
        user_id: int, 
        asset_ids: List[int], 
        tag_ids: List[int] = None,
        **campaign_data
    ) -> Dict[str, Any]:
        """Create campaign with assets and tags"""
        with transaction.atomic():
            # Create campaign
            campaign_data['user_id'] = user_id
            campaign = self.create(campaign_data)
            
            # Add assets to library
            if asset_ids:
                campaign_obj = Campaign.objects.get(id=campaign['id'])
                campaign_obj.library.add(*asset_ids)
            
            # Add tags
            if tag_ids:
                campaign_obj.tags.add(*tag_ids)
            
            return campaign
    
    def schedule_campaign(
        self, 
        campaign_id: int, 
        start_date: datetime, 
        end_date: datetime,
        posting_frequency: str = 'daily',
        custom_interval_days: Optional[int] = None
    ) -> bool:
        """Schedule a campaign with specific dates and frequency"""
        try:
            campaign = Campaign.objects.get(id=campaign_id)
            campaign.start_date = start_date
            campaign.end_date = end_date
            campaign.posting_frequency = posting_frequency
            if custom_interval_days:
                campaign.custom_interval_days = custom_interval_days
            campaign.save()
            return True
        except ObjectDoesNotExist:
            return False
    
    def get_next_post_date(self, campaign_id: int) -> Optional[datetime]:
        """Calculate next post date based on campaign frequency"""
        try:
            campaign = Campaign.objects.get(id=campaign_id)
            today = timezone.now().date()
            
            if not campaign.start_date or not campaign.end_date:
                return None
            
            if today < campaign.start_date:
                return campaign.start_date
            
            if today > campaign.end_date:
                return None
            
            # Calculate next post based on frequency
            if campaign.posting_frequency == 'daily':
                return today + timedelta(days=1)
            elif campaign.posting_frequency == 'weekly':
                return today + timedelta(weeks=1)
            elif campaign.posting_frequency == 'monthly':
                return today + timedelta(days=30)
            elif campaign.posting_frequency == 'custom' and campaign.custom_interval_days:
                return today + timedelta(days=campaign.custom_interval_days)
            
            return None
        except ObjectDoesNotExist:
            return None
    
    def mark_as_posted(self, campaign_id: int) -> bool:
        """Mark campaign as posted"""
        try:
            campaign = Campaign.objects.get(id=campaign_id)
            campaign.status = 'posted'
            campaign.save()
            return True
        except ObjectDoesNotExist:
            return False
    
    def get_campaigns_due_for_posting(self) -> List[Dict[str, Any]]:
        """Get campaigns that are due for posting (for Celery Beat)"""
        today = timezone.now().date()
        campaigns = Campaign.objects.filter(
            start_date__lte=today,
            end_date__gte=today,
            status='pending'
        )
        
        due_campaigns = []
        for campaign in campaigns:
            if self.is_time_to_post(campaign.id):
                serializer = self.serializer(campaign)
                due_campaigns.append(serializer.data)
        
        return due_campaigns
    
    def is_time_to_post(self, campaign_id: int) -> bool:
        """
        Check if it's time to post for a specific campaign
        Returns True if the campaign is due for posting based on its frequency
        """
        try:
            campaign = Campaign.objects.get(id=campaign_id)
            today = timezone.now().date()
            
            # Check if campaign is within its date range
            if campaign.start_date and today < campaign.start_date:
                return False
            
            if campaign.end_date and today > campaign.end_date:
                return False
            
            # Get the last post date for this campaign
            last_post_date = self.get_last_post_date(campaign_id)
            
            # If no previous posts, check if we should start posting
            if not last_post_date:
                # Start posting from the campaign start date or today
                start_date = campaign.start_date or today
                return today >= start_date
            
            # Calculate when the next post should be based on frequency
            next_post_date = self.calculate_next_post_date(last_post_date, campaign.posting_frequency, campaign.custom_interval_days)
            
            return today >= next_post_date
            
        except ObjectDoesNotExist:
            return False
    
    def get_last_post_date(self, campaign_id: int) -> Optional[datetime]:
        """
        Get the date of the last post for a campaign
        Returns None if no posts have been made yet
        """
        try:
            # Get the most recent generated content for this campaign
            latest_content = GeneratedContent.objects.filter(
                campaign_id=campaign_id
            ).order_by('-created_at').first()
            
            if latest_content:
                return latest_content.created_at
            
            return None
        except Exception:
            return None
    
    def calculate_next_post_date(
        self, 
        last_post_date: datetime, 
        posting_frequency: str, 
        custom_interval_days: Optional[int] = None
    ) -> datetime:
        """
        Calculate the next post date based on the last post date and frequency
        """
        if posting_frequency == 'daily':
            return last_post_date + timedelta(days=1)
        elif posting_frequency == 'weekly':
            return last_post_date + timedelta(weeks=1)
        elif posting_frequency == 'monthly':
            # Approximate month as 30 days
            return last_post_date + timedelta(days=30)
        elif posting_frequency == 'custom' and custom_interval_days:
            return last_post_date + timedelta(days=custom_interval_days)
        else:
            # Default to daily if frequency is not recognized
            return last_post_date + timedelta(days=1)
    
    def get_days_until_next_post(self, campaign_id: int) -> Optional[int]:
        """
        Get the number of days until the next post is due
        Returns None if campaign is not found or not active
        """
        try:
            campaign = Campaign.objects.get(id=campaign_id)
            today = timezone.now().date()
            
            # Check if campaign is active
            if campaign.start_date and today < campaign.start_date:
                return (campaign.start_date - today).days
            
            if campaign.end_date and today > campaign.end_date:
                return None
            
            # Get last post date
            last_post_date = self.get_last_post_date(campaign_id)
            
            if not last_post_date:
                # No posts yet, check if we should start
                start_date = campaign.start_date or today
                return max(0, (start_date - today).days)
            
            # Calculate next post date
            next_post_date = self.calculate_next_post_date(
                last_post_date, 
                campaign.posting_frequency, 
                campaign.custom_interval_days
            )
            
            days_until = (next_post_date.date() - today).days
            return max(0, days_until)
            
        except ObjectDoesNotExist:
            return None
    
    def get_campaign_posting_schedule(self, campaign_id: int) -> Dict[str, Any]:
        """
        Get detailed posting schedule information for a campaign
        """
        try:
            campaign = Campaign.objects.get(id=campaign_id)
            today = timezone.now().date()
            
            last_post_date = self.get_last_post_date(campaign_id)
            is_due = self.is_time_to_post(campaign_id)
            days_until_next = self.get_days_until_next_post(campaign_id)
            
            schedule_info = {
                'campaign_id': campaign_id,
                'campaign_name': f"Campaign by {campaign.user.username}",
                'posting_frequency': campaign.posting_frequency,
                'custom_interval_days': campaign.custom_interval_days,
                'start_date': campaign.start_date,
                'end_date': campaign.end_date,
                'status': campaign.status,
                'last_post_date': last_post_date,
                'is_due_for_posting': is_due,
                'days_until_next_post': days_until_next,
                'is_active': campaign.start_date <= today <= campaign.end_date if campaign.start_date and campaign.end_date else True
            }
            
            if last_post_date:
                next_post_date = self.calculate_next_post_date(
                    last_post_date,
                    campaign.posting_frequency,
                    campaign.custom_interval_days
                )
                schedule_info['next_post_date'] = next_post_date
            
            return schedule_info
            
        except ObjectDoesNotExist:
            return {'error': 'Campaign not found'}
    
    def get_all_campaign_schedules(self, user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Get posting schedules for all campaigns (or user's campaigns)
        """
        campaigns = Campaign.objects.all()
        if user_id:
            campaigns = campaigns.filter(user_id=user_id)
        
        schedules = []
        for campaign in campaigns:
            schedule = self.get_campaign_posting_schedule(campaign.id)
            schedules.append(schedule)
        
        return schedules


class GeneratedContentController(BaseController):
    """Controller for GeneratedContent model operations"""
    
    def __init__(self):
        super().__init__(GeneratedContent, GeneratedContentSerializer)
    
    def get_by_campaign(self, campaign_id: int) -> List[Dict[str, Any]]:
        """Get all generated content for a specific campaign"""
        return self.get_all(campaign_id=campaign_id)
    
    def get_by_platform(self, platform: str) -> List[Dict[str, Any]]:
        """Get generated content by platform"""
        return self.get_all(platform=platform)
    
    def generate_linkedin_content(self, asset_id: int, campaign_id: int) -> Dict[str, Any]:
        """Generate LinkedIn content using OpenAI"""
        try:
            asset = Asset.objects.get(id=asset_id)
            campaign = Campaign.objects.get(id=campaign_id)
            
            # Prepare prompt
            prompt = None
            if asset.text:
                prompt = asset.text
            elif asset.prompt:
                prompt = asset.prompt
            elif asset.video:
                prompt = "Describe and create a LinkedIn post for the following video asset."
            elif asset.photo:
                prompt = "Describe and create a LinkedIn post for the following photo asset."
            
            if not prompt:
                raise ValidationError("No content available for generation")
            
            # Generate content using OpenAI
            openai.api_key = os.getenv('OPENAI_API_KEY')
            if not openai.api_key:
                raise ValidationError("OpenAI API key not configured")
            
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that creates engaging LinkedIn posts."},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=200,
            )
            generated_content = response.choices[0].message['content']
            
            # Save generated content
            content_data = {
                'campaign_id': campaign_id,
                'platform': 'linkedin',
                'content': generated_content,
                'image': asset.photo if asset.photo else None,
            }
            
            content = self.create(content_data)
            
            # Mark asset as used by AI
            from .controllers import AssetController
            asset_controller = AssetController()
            asset_controller.mark_as_used_by_ai(asset_id)
            
            return content
            
        except ObjectDoesNotExist:
            raise ValidationError("Asset or Campaign not found")
        except Exception as e:
            raise ValidationError(f"Error generating content: {str(e)}")
    
    def generate_content_for_campaign(self, campaign_id: int) -> List[Dict[str, Any]]:
        """Generate content for all assets in a campaign"""
        try:
            campaign = Campaign.objects.get(id=campaign_id)
            assets = campaign.library.all()
            generated_contents = []
            
            for asset in assets:
                if asset.video or asset.photo or asset.text or asset.prompt:
                    content = self.generate_linkedin_content(asset.id, campaign_id)
                    generated_contents.append(content)
            
            return generated_contents
        except ObjectDoesNotExist:
            raise ValidationError("Campaign not found")


 