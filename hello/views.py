from django.shortcuts import render
from django.http import HttpResponse
from rest_framework import viewsets
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from rest_framework.parsers import MultiPartParser, FormParser
from django.utils import timezone
from django.contrib.auth import get_user_model

from .models import User, Tag, Asset, Campaign, GeneratedContent
from .serializers import UserSerializer, TagSerializer, AssetSerializer, CampaignSerializer, GeneratedContentSerializer
from .controllers import (
    UserController, TagController, AssetController, 
    CampaignController, GeneratedContentController
)

# Initialize controllers
user_controller = UserController()
tag_controller = TagController()
asset_controller = AssetController()
campaign_controller = CampaignController()
generated_content_controller = GeneratedContentController()


def show_hello(request): 
    return render(request, 'hello/main_page.html')


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer

class TagViewSet(viewsets.ModelViewSet):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer

class AssetViewSet(viewsets.ModelViewSet):
    queryset = Asset.objects.all()
    serializer_class = AssetSerializer

class CampaignViewSet(viewsets.ModelViewSet):
    queryset = Campaign.objects.all()
    serializer_class = CampaignSerializer

class GeneratedContentViewSet(viewsets.ModelViewSet):
    queryset = GeneratedContent.objects.all()
    serializer_class = GeneratedContentSerializer


class LinkedInCampaignAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user
        scheduled_time = request.data.get('scheduled_time', timezone.now())
        platforms = request.data.get('platforms', ['linkedin'])
        tag_ids = request.data.get('tags', [])
        asset_ids = request.data.get('library', [])
        status_value = request.data.get('status', 'pending')

        try:
            # Create campaign using controller
            campaign_data = {
                'scheduled_time': scheduled_time,
                'platforms': platforms,
                'status': status_value,
            }
            
            campaign = campaign_controller.create_campaign_with_assets(
                user_id=user.id,
                asset_ids=asset_ids,
                tag_ids=tag_ids,
                **campaign_data
            )

            # Get a random asset from the campaign's library
            selected_asset = asset_controller.get_random_asset(user.id)
            
            asset_data = None
            generated_content = None
            gen_content_obj = None
            
            if selected_asset:
                asset_data = selected_asset
                # Generate content using controller
                try:
                    gen_content_obj = generated_content_controller.generate_linkedin_content(
                        asset_id=selected_asset['id'],
                        campaign_id=campaign['id']
                    )
                    generated_content = gen_content_obj['content']
                except Exception as e:
                    generated_content = f"Error generating content: {e}"

            return Response({
                'campaign': campaign,
                'selected_asset': asset_data,
                'generated_content': generated_content,
                'generated_content_obj': gen_content_obj,
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)


class AssetCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        user = request.user
        video = request.data.get('video')
        prompt = request.data.get('prompt')
        text = request.data.get('text')
        photo = request.data.get('photo')
        tag_ids = request.data.getlist('tags')

        try:
            # Create asset using controller
            asset_data = {
                'user': user.id,
                'video': video,
                'prompt': prompt,
                'text': text,
                'photo': photo,
            }
            
            asset = asset_controller.create(asset_data)
            
            # Add tags if provided
            if tag_ids:
                asset_controller.add_tags(asset['id'], tag_ids)

            return Response(asset, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)


# Additional API views using controllers
class CampaignScheduleAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        """Schedule a campaign with specific dates and frequency"""
        campaign_id = request.data.get('campaign_id')
        start_date = request.data.get('start_date')
        end_date = request.data.get('end_date')
        posting_frequency = request.data.get('posting_frequency', 'daily')
        custom_interval_days = request.data.get('custom_interval_days')
        
        try:
            success = campaign_controller.schedule_campaign(
                campaign_id=campaign_id,
                start_date=start_date,
                end_date=end_date,
                posting_frequency=posting_frequency,
                custom_interval_days=custom_interval_days
            )
            
            if success:
                return Response({'message': 'Campaign scheduled successfully'}, status=status.HTTP_200_OK)
            else:
                return Response({'error': 'Campaign not found'}, status=status.HTTP_404_NOT_FOUND)
                
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class ActiveCampaignsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Get all active campaigns"""
        try:
            campaigns = campaign_controller.get_active_campaigns()
            return Response(campaigns, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class UserAssetsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Get all assets for the current user"""
        try:
            assets = asset_controller.get_by_user(request.user.id)
            return Response(assets, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class PopularTagsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Get popular tags"""
        limit = request.query_params.get('limit', 10)
        try:
            tags = tag_controller.get_popular_tags(limit=int(limit))
            return Response(tags, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class AssetUsageAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Get asset usage statistics and lists"""
        usage_type = request.query_params.get('type', 'stats')  # stats, unused, used, most_used
        
        try:
            if usage_type == 'stats':
                stats = asset_controller.get_asset_usage_stats(request.user.id)
                return Response(stats, status=status.HTTP_200_OK)
            elif usage_type == 'unused':
                assets = asset_controller.get_unused_assets(request.user.id)
                return Response(assets, status=status.HTTP_200_OK)
            elif usage_type == 'used':
                assets = asset_controller.get_used_assets(request.user.id)
                return Response(assets, status=status.HTTP_200_OK)
            elif usage_type == 'most_used':
                limit = request.query_params.get('limit', 10)
                assets = asset_controller.get_most_used_assets(limit=int(limit), user_id=request.user.id)
                return Response(assets, status=status.HTTP_200_OK)
            else:
                return Response({'error': 'Invalid usage type'}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    def post(self, request):
        """Mark asset as used by AI"""
        asset_id = request.data.get('asset_id')
        
        if not asset_id:
            return Response({'error': 'asset_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            success = asset_controller.mark_as_used_by_ai(asset_id)
            if success:
                return Response({'message': 'Asset marked as used successfully'}, status=status.HTTP_200_OK)
            else:
                return Response({'error': 'Asset not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class RandomUnusedAssetAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Get a random unused asset for content generation"""
        try:
            asset = asset_controller.get_random_unused_asset(request.user.id)
            if asset:
                return Response(asset, status=status.HTTP_200_OK)
            else:
                return Response({'message': 'No unused assets available'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class CampaignScheduleCheckAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Check if campaigns are due for posting"""
        campaign_id = request.query_params.get('campaign_id')
        
        try:
            if campaign_id:
                # Check specific campaign
                is_due = campaign_controller.is_time_to_post(int(campaign_id))
                days_until = campaign_controller.get_days_until_next_post(int(campaign_id))
                schedule = campaign_controller.get_campaign_posting_schedule(int(campaign_id))
                
                return Response({
                    'campaign_id': campaign_id,
                    'is_due_for_posting': is_due,
                    'days_until_next_post': days_until,
                    'schedule': schedule
                }, status=status.HTTP_200_OK)
            else:
                # Get all campaigns due for posting
                due_campaigns = campaign_controller.get_campaigns_due_for_posting()
                return Response({
                    'due_campaigns': due_campaigns,
                    'count': len(due_campaigns)
                }, status=status.HTTP_200_OK)
                
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class CampaignSchedulesAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Get posting schedules for all user's campaigns"""
        try:
            schedules = campaign_controller.get_all_campaign_schedules(request.user.id)
            return Response(schedules, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class CampaignScheduleDetailAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, campaign_id):
        """Get detailed posting schedule for a specific campaign"""
        try:
            schedule = campaign_controller.get_campaign_posting_schedule(campaign_id)
            if 'error' in schedule:
                return Response(schedule, status=status.HTTP_404_NOT_FOUND)
            return Response(schedule, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

