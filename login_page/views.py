from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib import messages
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Count, Q
from datetime import datetime, timedelta
import calendar
from admin_page.models import Member
from .models import SignInOut

# Create your views here.
def login(request):
    # Check if user is already authenticated
    if request.user.is_authenticated:
        # Redirect to appropriate dashboard based on user role
        if request.user.is_superuser or request.user.is_staff:
            return redirect('admin_dashboard')
        else:
            return redirect('user_dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # Authenticate user
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            # Login the user
            auth_login(request, user)
            
            # Check if user is superuser/admin
            if user.is_superuser or user.is_staff:
                return redirect('admin_dashboard')
            else:
                return redirect('user_dashboard')
        else:
            # Authentication failed
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'login.html')

def logout(request):
    """Logout view to handle user logout"""
    auth_logout(request)
    messages.success(request, 'You have been successfully logged out.')
    return redirect('login')

def signin(request):
    # Get today's statistics
    today = timezone.now().date()
    
    # Count signed in members today
    signed_in_today = SignInOut.objects.filter(
        date=today,
        status='IN'
    ).values('member').distinct().count()
    
    # Count by gender (members who signed in today)
    signed_in_members = SignInOut.objects.filter(
        date=today,
        status='IN'
    ).values_list('member', flat=True).distinct()
    
    gentlemen_count = Member.objects.filter(
        id__in=signed_in_members,
        gender='M'
    ).count()
    
    ladies_count = Member.objects.filter(
        id__in=signed_in_members,
        gender='F'
    ).count()
    
    context = {
        'signed_in_count': signed_in_today,
        'gentlemen_count': gentlemen_count,
        'ladies_count': ladies_count,
        'day_count': today.day,
    }
    
    return render(request, 'sign_in_out.html', context)

def process_signin_out(request):
    if request.method == 'POST':
        id_number = request.POST.get('id_number', '').strip()
        
        if not id_number:
            messages.error(request, 'Please enter your ID number.')
            return redirect('signin')
        
        try:
            # Check if member exists
            member = Member.objects.get(id_number=id_number)
            
            # Check current status
            current_status = SignInOut.get_current_status(member)
            
            if current_status == 'IN':
                # Member is signed in, so sign them out
                SignInOut.objects.create(
                    member=member,
                    status='OUT'
                )
                messages.success(request, f'Successfully signed out! Goodbye, {member.full_name}!')
            else:
                # Member is not signed in or signed out, so sign them in
                SignInOut.objects.create(
                    member=member,
                    status='IN'
                )
                messages.success(request, f'Successfully signed in! Welcome, {member.full_name}!')
                
        except Member.DoesNotExist:
            messages.error(request, 'ID number not found. Please contact the administrator.')
        except Exception as e:
            messages.error(request, 'An error occurred. Please try again.')
    
    return redirect('signin')

def get_calendar_data(request):
    """Get sign-in data for calendar display"""
    if request.method == 'GET':
        year = int(request.GET.get('year', timezone.now().year))
        month = int(request.GET.get('month', timezone.now().month))
        
        # Get first and last day of the month
        first_day = datetime(year, month, 1).date()
        if month == 12:
            last_day = datetime(year + 1, 1, 1).date() - timedelta(days=1)
        else:
            last_day = datetime(year, month + 1, 1).date() - timedelta(days=1)
        
        # Get sign-in counts for each day in the month
        signin_data = SignInOut.objects.filter(
            date__gte=first_day,
            date__lte=last_day,
            status='IN'
        ).values('date').annotate(
            count=Count('id')
        ).order_by('date')
        
        # Convert to dictionary for easier lookup
        data_dict = {item['date'].strftime('%Y-%m-%d'): item['count'] for item in signin_data}
        
        # Generate calendar data
        cal = calendar.monthcalendar(year, month)
        calendar_data = []
        
        for week in cal:
            week_data = []
            for day in week:
                if day == 0:
                    week_data.append(None)  # Empty cell for days from other months
                else:
                    date_str = f"{year}-{month:02d}-{day:02d}"
                    count = data_dict.get(date_str, 0)
                    week_data.append({
                        'day': day,
                        'date': date_str,
                        'count': count,
                        'is_today': date_str == timezone.now().date().strftime('%Y-%m-%d')
                    })
            calendar_data.append(week_data)
        
        return JsonResponse({
            'calendar_data': calendar_data,
            'month_name': calendar.month_name[month],
            'year': year,
            'month': month
        })
    
    return JsonResponse({'error': 'Invalid request'}, status=400)

def get_date_details(request):
    """Get detailed sign-in information for a specific date"""
    if request.method == 'GET':
        date_str = request.GET.get('date')
        if not date_str:
            return JsonResponse({'error': 'Date parameter required'}, status=400)
        
        try:
            date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return JsonResponse({'error': 'Invalid date format'}, status=400)
        
        # Get all sign-ins for the date
        signins = SignInOut.objects.filter(
            date=date_obj,
            status='IN'
        ).select_related('member').order_by('timestamp')
        
        # Get sign-in count by gender
        male_count = signins.filter(member__gender='M').count()
        female_count = signins.filter(member__gender='F').count()
        
        # Get recent sign-ins (last 10)
        recent_signins = []
        for signin in signins[:10]:
            recent_signins.append({
                'member_name': signin.member.full_name,
                'id_number': signin.member.id_number,
                'time': signin.timestamp.strftime('%H:%M:%S'),
                'gender': signin.member.gender
            })
        
        return JsonResponse({
            'date': date_str,
            'total_signins': signins.count(),
            'male_count': male_count,
            'female_count': female_count,
            'recent_signins': recent_signins,
            'day_number': date_obj.day,
            'formatted_date': date_obj.strftime('%A, %B %d, %Y').upper()
        })
    
    return JsonResponse({'error': 'Invalid request'}, status=400)   