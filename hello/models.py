from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from django.conf import settings

class User(AbstractUser):
    is_verified = models.BooleanField(default=False)

    def __str__(self):
        return self.username

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'

class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']
        verbose_name = 'Tag'
        verbose_name_plural = 'Tags'

class Asset(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='assets')
    video = models.FileField(upload_to='assets/videos/', blank=True, null=True)
    prompt = models.TextField(blank=True, null=True)
    text = models.TextField(blank=True, null=True)
    photo = models.ImageField(upload_to='assets/photos/', blank=True, null=True)
    tags = models.ManyToManyField(Tag, related_name='assets', blank=True)
    uploaded_at = models.DateTimeField(default=timezone.now)
    # Usage tracking fields
    is_used_by_ai = models.BooleanField(default=False, help_text="Whether this asset has been used by AI for content generation")
    used_at = models.DateTimeField(null=True, blank=True, help_text="When this asset was last used by AI")
    usage_count = models.PositiveIntegerField(default=0, help_text="Number of times this asset has been used by AI")

    def __str__(self):
        types = []
        if self.video:
            types.append('video')
        if self.prompt:
            types.append('prompt')
        if self.text:
            types.append('text')
        if self.photo:
            types.append('photo')
        types_str = ', '.join(types) if types else 'empty'
        return f"Asset ({types_str}) by {self.user.username} at {self.uploaded_at}"

    class Meta:
        ordering = ['-uploaded_at']
        verbose_name = 'Asset'
        verbose_name_plural = 'Assets'

class Campaign(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('posted', 'Posted'),
    ]
    POSTING_FREQUENCY_CHOICES = [
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
        ('custom', 'Custom Interval'),
    ]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='campaigns')
    tags = models.ManyToManyField(Tag, related_name='campaigns', blank=True)
    scheduled_time = models.DateTimeField()
    platforms = models.JSONField(default=list, blank=True, null=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    library = models.ManyToManyField('Asset', related_name='campaigns', blank=True)
    # Scheduling fields
    start_date = models.DateField(null=True, blank=True, help_text="Campaign start date")
    end_date = models.DateField(null=True, blank=True, help_text="Campaign end date")
    posting_frequency = models.CharField(
        max_length=10,
        choices=POSTING_FREQUENCY_CHOICES,
        default='daily',
        help_text="How often to post during the campaign interval"
    )
    custom_interval_days = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="If posting frequency is custom, number of days between posts"
    )
    def __str__(self):
        return f"Campaign by {self.user.username} ({self.status}) at {self.scheduled_time}" 

    class Meta:
        ordering = ['-scheduled_time']
        verbose_name = 'Campaign'
        verbose_name_plural = 'Campaigns'

class GeneratedContent(models.Model):
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='generated_contents')
    platform = models.CharField(max_length=50)
    content = models.TextField()
    image = models.ImageField(upload_to='generated_images/', blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Generated for {self.platform} at {self.created_at}" 

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Generated Content'
        verbose_name_plural = 'Generated Contents'
