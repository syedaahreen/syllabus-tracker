from .models import Announcement, UserProfile

def notifications(request):
    if request.user.is_authenticated:
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        unread_count = Announcement.objects.exclude(
            teacher=request.user
        ).count()
        return {
            'unread_announcements': unread_count,
            'profile': profile,
        }
    return {'profile': None}