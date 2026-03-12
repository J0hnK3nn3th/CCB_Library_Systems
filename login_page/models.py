from django.db import models
from django.utils import timezone
from admin_page.models import Member

# Create your models here.
class SignInOut(models.Model):
    STATUS_CHOICES = [
        ('IN', 'Signed In'),
        ('OUT', 'Signed Out'),
    ]
    
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='signin_records')
    status = models.CharField(max_length=3, choices=STATUS_CHOICES)
    timestamp = models.DateTimeField(default=timezone.now)
    date = models.DateField(default=timezone.now)
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name = "Sign In/Out Record"
        verbose_name_plural = "Sign In/Out Records"
    
    def __str__(self):
        return f"{self.member.id_number} - {self.get_status_display()} at {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"
    
    @classmethod
    def get_current_status(cls, member):
        """Get the current sign in/out status for a member today"""
        today = timezone.now().date()
        latest_record = cls.objects.filter(
            member=member,
            date=today
        ).order_by('-timestamp').first()
        
        if latest_record:
            return latest_record.status
        return None
    
    @classmethod
    def is_signed_in(cls, member):
        """Check if member is currently signed in today"""
        return cls.get_current_status(member) == 'IN'
