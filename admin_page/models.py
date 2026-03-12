from django.db import models

# Create your models here.
class Member(models.Model):
    GENDER_CHOICES = [
        ('M', 'M'),
        ('F', 'F'),
    ]
    
    id_number = models.CharField(max_length=20, unique=True, verbose_name="ID Number")
    first_name = models.CharField(max_length=100, verbose_name="First Name")
    last_name = models.CharField(max_length=100, verbose_name="Last Name")
    middle_initial = models.CharField(max_length=5, blank=True, verbose_name="Middle Initial")
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True, verbose_name="Gender")
    program = models.CharField(max_length=200, verbose_name="Program")
    section = models.CharField(max_length=50, blank=True, verbose_name="Section")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['id_number']
        verbose_name = "Member"
        verbose_name_plural = "Members"
    
    def __str__(self):
        return f"{self.id_number} - {self.first_name} {self.last_name}"
    
    @property
    def full_name(self):
        if self.middle_initial:
            return f"{self.first_name} {self.middle_initial}. {self.last_name}"
        return f"{self.first_name} {self.last_name}"
