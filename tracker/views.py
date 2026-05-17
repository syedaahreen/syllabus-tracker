from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Sum, Count, Q
from datetime import timedelta, date, datetime
import json
import random
from .models import FocusTask
from .models import FocusTask
from .models import (
    TimetableEntry,
    UserProfile,
    Subject,
    Topic,
    StudySession,
    Goal,
    Resource,
    Feedback,
    DirectMessage,
    TopicCompletion
)

from .forms import (
    CustomSignUpForm,
    CustomLoginForm,
    UserProfileForm,
    SubjectForm,
    TopicForm,
    StudySessionForm,
    GoalForm
)
 
 
def landing(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'tracker/landing.html')
 
 
def demo(request):
    return render(request, 'tracker/demo.html')
 
 
def signup_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = CustomSignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            role = request.POST.get('role', 'student')
            profile = user.profile
            profile.role = role
            profile.save()
            login(request, user)
            messages.success(request, f'Welcome to Syllabus Tracker, {user.first_name}! 🎉')
            if role == 'teacher':
                return redirect('teacher_dashboard')
            if role == 'principal':
                return redirect('principal_dashboard')
            return redirect('dashboard')
    else:
        form = CustomSignUpForm()
    return render(request, 'tracker/signup.html', {'form': form})
 
 
def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = CustomLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Welcome back, {user.first_name or user.username}!')
            profile, _ = UserProfile.objects.get_or_create(user=user)
            if profile.role == 'teacher':
                return redirect('teacher_dashboard')
            if profile.role == 'principal':
                return redirect('principal_dashboard')
            return redirect('dashboard')
    else:
        form = CustomLoginForm()
    return render(request, 'tracker/login.html', {'form': form})
 
 
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('landing')
# ==========================================
# STUDY STREAK CALCULATOR
# ==========================================

def calculate_streak(user):

    streak = 0
    current_day = timezone.localdate()

    while True:

        studied = StudySession.objects.filter(
            user=user,
            date=current_day
        ).exists()

        if studied:
            streak += 1
            current_day -= timedelta(days=1)
        else:
            break

    return streak


# ==========================================
# WEEKLY CHART DATA
# ==========================================

def get_weekly_chart_data(user):

    labels = []
    data = []

    for i in range(6, -1, -1):

        day = timezone.localdate() - timedelta(days=i)

        labels.append(day.strftime("%a"))

        total_sessions = StudySession.objects.filter(
            user=user,
            date=day
        ).count()

        data.append(total_sessions)

    return {
        'labels': labels,
        'data': data
    }


# ==========================================
# DAILY QUOTES
# ==========================================

def get_daily_quote():

    quotes = [

        "Success is built one completed topic at a time.",

        "Consistency beats intensity every single day.",

        "Your future self will thank you for studying today.",

        "Small progress is still progress.",

        "Discipline creates academic freedom.",

        "Every topic completed is one step closer to mastery.",

        "Focus on progress, not perfection.",

        "Learning compounds like interest."
    ]

    return random.choice(quotes)

@login_required
def dashboard(request):
    if request.method == "POST":

         task = request.POST.get("focus_task")

         if task:

               FocusTask.objects.create(

                       user=request.user,

                        title=task

               )
    profile, _ = UserProfile.objects.get_or_create(
        user=request.user
    )

    # =========================================
    # REDIRECT TEACHERS
    # =========================================

    if profile.role == 'teacher':

        return redirect(
            'teacher_dashboard'
        )

    today = timezone.localdate()

    # =========================================
    # STUDY SESSIONS
    # =========================================

    sessions_today = StudySession.objects.filter(
        user=request.user,
        date=today,
        session_type='pomodoro'
    )

    total_minutes_today = (
        sessions_today.count() * 25
    )

    # =========================================
    # SUBJECTS
    # =========================================

    subjects = Subject.objects.filter(
        is_active=True,
        user__profile__role='teacher'
    ).prefetch_related('topics')

    total_subjects = subjects.count()

    total_topics = Topic.objects.filter(
        subject__in=subjects
    ).count()

    completed_topics = TopicCompletion.objects.filter(
        student=request.user
    ).count()

    pending_topics = (
        total_topics - completed_topics
    )

    # =========================================
    # OVERALL PROGRESS
    # =========================================

    overall_progress = 0

    if total_topics > 0:

        overall_progress = int(
            (completed_topics / total_topics) * 100
        )

    # =========================================
    # RECENT COMPLETIONS
    # =========================================

    recent_completions = (
        TopicCompletion.objects.filter(
            student=request.user
        )
        .select_related(
            'topic',
            'topic__subject'
        )
        .order_by('-completed_at')[:6]
    )

    # =========================================
    # STUDY STREAK
    # =========================================

    streak = calculate_streak(
        request.user
    )

    # =========================================
    # WEEKLY ACTIVITY
    # =========================================

    weekly_chart = get_weekly_chart_data(
        request.user
    )

    # =========================================
    # SUBJECT PROGRESS
    # =========================================

    subjects_data = []

    for subject in subjects:

        total = subject.topics.count()

        completed = TopicCompletion.objects.filter(
            student=request.user,
            topic__subject=subject
        ).count()

        percent = 0

        if total > 0:

            percent = round(
                (completed / total) * 100
            )

        subjects_data.append({

            'name': subject.name,

            'color': subject.color,

            'percent': percent,

            'completed': completed,

            'total': total,

            'remaining': total - completed,
        })

    # =========================================
    # TOP SUBJECT
    # =========================================

    top_subject = None

    if subjects_data:

        top_subject = max(
            subjects_data,
            key=lambda x: x['percent']
        )

    # =========================================
    # WEAK SUBJECT
    # =========================================

    weak_subject = None

    if subjects_data:

        weak_subject = min(
            subjects_data,
            key=lambda x: x['percent']
        )

    # =========================================
    # MOTIVATION MESSAGE
    # =========================================

    motivation = "Keep pushing forward 🚀"

    if overall_progress >= 90:

        motivation = (
            "Outstanding work. "
            "You're almost done 🔥"
        )

    elif overall_progress >= 75:

        motivation = (
            "Excellent consistency 💪"
        )

    elif overall_progress >= 50:

        motivation = (
            "Good progress so far ✨"
        )

    elif overall_progress >= 25:

        motivation = (
            "Small progress every day matters 📚"
        )

    # =========================================
    # PRODUCTIVITY STATUS
    # =========================================

    productivity_status = "Low"

    if total_minutes_today >= 180:

        productivity_status = (
            "Extremely Productive"
        )

    elif total_minutes_today >= 120:

        productivity_status = (
            "Highly Productive"
        )

    elif total_minutes_today >= 60:

        productivity_status = "Good"

    elif total_minutes_today >= 25:

        productivity_status = "Moderate"

    # =========================================
    # DAILY QUOTES
    # =========================================

    quotes = [

        "Success is built one topic at a time.",

        "Consistency beats motivation.",

        "Every completed chapter brings you closer to mastery.",

        "Discipline today creates success tomorrow.",

        "Your future self will thank you for studying today.",

        "Small improvements every day lead to huge results.",

        "Progress matters more than perfection.",

        "Keep learning. Keep growing.",
    ]

    daily_quote = random.choice(
        quotes
    )

    # =========================================
    # COMPLETION RATE
    # =========================================

    completion_rate = 0

    if total_topics > 0:

        completion_rate = round(
            (completed_topics / total_topics) * 100
        )

    # =========================================
    # NEXT MILESTONE
    # =========================================

    next_milestone = (
        ((overall_progress // 10) + 1) * 10
    )

    if next_milestone > 100:

        next_milestone = 100

    # =========================================
    # UPCOMING TARGET
    # =========================================

    topics_needed = (
        total_topics - completed_topics
    )
    weekly_data = [40, 65, 80, 55, 95, 70, 88]
    focus_tasks = FocusTask.objects.filter(
    user=request.user,
    completed=False
    ).order_by('-created_at')

    # =========================================
    # CONTEXT
    # =========================================

    context = {

        'profile': profile,
        "focus_tasks": focus_tasks,
        # Study Stats
        'sessions_today': sessions_today.count(),

        'total_minutes_today': total_minutes_today,

        'productivity_status': productivity_status,
        "weekly_data": weekly_data,
        # Subject Stats
        'total_subjects': total_subjects,

        'total_topics': total_topics,

        'completed_topics': completed_topics,

        'pending_topics': pending_topics,

        # Progress
        'overall_progress': overall_progress,

        'completion_rate': completion_rate,

        'next_milestone': next_milestone,

        # Activity
        'recent_completions': recent_completions,

        'subjects_data': subjects_data,

        # Performance
        'streak': streak,

        'motivation': motivation,

        'top_subject': top_subject,

        'weak_subject': weak_subject,

        # Productivity
        'topics_needed': topics_needed,

        # Charts
        'weekly_labels': json.dumps(
            weekly_chart['labels']
        ),

        'weekly_data': json.dumps(
            weekly_chart['data']
        ),

        # Quotes
        'daily_quote': daily_quote,

        # Focus Tasks
        'focus_tasks': focus_tasks,
    }
   
    return render(

        request,

        'tracker/dashboard.html',

        context
    )
def calculate_streak(user):
    today = timezone.now().date()
    streak = 0
    check_date = today
    while True:
        has_session = StudySession.objects.filter(user=user, date=check_date).exists()
        if has_session:
            streak += 1
            check_date -= timedelta(days=1)
        else:
            break
    return streak
 
 
def get_weekly_chart_data(user):
    days = []
    values = []
    today = timezone.now().date()
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        minutes = StudySession.objects.filter(
            user=user, date=day
        ).aggregate(total=Sum('duration_minutes'))['total'] or 0
        days.append(day.strftime('%a'))
        values.append(round(minutes / 60, 1))
    return {'labels': days, 'data': values}
 
@login_required
def subjects_list(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if profile.role == 'student':
        subjects = Subject.objects.filter(
            is_active=True,
            user__profile__role='teacher'
        )
        # Build per-student progress for each subject
        subjects_data = []
        for subject in subjects:
            total = subject.topics.count()
            completed = TopicCompletion.objects.filter(
                student=request.user,
                topic__subject=subject
            ).count()
            percent = round((completed / total * 100) if total > 0 else 0)
            subjects_data.append({
                'subject': subject,
                'total': total,
                'completed': completed,
                'percent': percent,
            })
    else:
        subjects = Subject.objects.filter(user=request.user, is_active=True)
        subjects_data = []
        for subject in subjects:
            total = subject.topics.count()
            completed = TopicCompletion.objects.filter(
                topic__subject=subject
            ).count()
            percent = round((completed / total * 100) if total > 0 else 0)
            subjects_data.append({
                'subject': subject,
                'total': total,
                'completed': completed,
                'percent': percent,
            })

    form = SubjectForm()

    return render(request, 'tracker/subjects.html', {
        'subjects': subjects,
        'subjects_data': subjects_data,
        'form': form,
        'profile': profile,
    })
@login_required
def subject_create(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if profile.role == 'student':
        return redirect('subjects_list')

    if request.method == 'POST':
        form = SubjectForm(request.POST)
        if form.is_valid():
            subject = form.save(commit=False)
            subject.user = request.user
            subject.save()

            messages.success(request, f'Subject "{subject.name}" created successfully!')

            return redirect('subjects_list')  # ✅ FIXED

    return redirect('subjects_list')
@login_required
def subject_detail(request, pk):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if profile.role == 'student':
        subject = get_object_or_404(Subject, pk=pk)
    else:
        subject = get_object_or_404(Subject, pk=pk, user=request.user)

    topics = subject.topics.all()
    total_topics = topics.count()

    if profile.role == 'student':
        # Count completions for THIS student only
        from .models import TopicCompletion
        completed_topics = TopicCompletion.objects.filter(
            student=request.user,
            topic__subject=subject
        ).count()
    else:
        # Teacher sees total completed across all students (or just topic count)
        completed_topics = topics.count()  # teacher sees all topics

    pending_topics = total_topics - completed_topics
    progress = round((completed_topics / total_topics * 100) if total_topics > 0 else 0)

    # Tag each topic with whether THIS student completed it
    from .models import TopicCompletion
    completed_topic_ids = set(
        TopicCompletion.objects.filter(
            student=request.user,
            topic__subject=subject
        ).values_list('topic_id', flat=True)
    )

    topics_with_status = []
    for topic in topics:
        topics_with_status.append({
            'topic': topic,
            'is_completed': topic.pk in completed_topic_ids,
            
        })

    # Teacher: see all students and their completion per topic
    student_progress = []
    if profile.role == 'teacher':
        from django.contrib.auth.models import User as AuthUser
        students = AuthUser.objects.filter(profile__role='student')
        for student in students:
            completed_ids = set(
                TopicCompletion.objects.filter(
                    student=student,
                    topic__subject=subject
                ).values_list('topic_id', flat=True)
            )
            student_progress.append({
                'student': student,
                'completed': len(completed_ids),
                'total': total_topics,
                'percent': round((len(completed_ids) / total_topics * 100) if total_topics > 0 else 0),
                'completed_ids': completed_ids,
            })

    context = {
        'subject': subject,
        'topics': topics,
        'topics_with_status': topics_with_status,
        'total_topics': total_topics,
        'completed_topics': completed_topics,
        'pending_topics': pending_topics,
        'progress': progress,
        'profile': profile,
        'topic_form': TopicForm(),
        'student_progress': student_progress,
    }

    return render(request, 'tracker/subject_detail.html', context)
@login_required
def subject_edit(request, pk):
    subject = get_object_or_404(Subject, pk=pk, user=request.user)
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if profile.role == 'student':
        return redirect('subject_detail', pk=pk)
    if request.method == 'POST':
        form = SubjectForm(request.POST, instance=subject)
        if form.is_valid():
            form.save()
            messages.success(request, 'Subject updated successfully!')
            return redirect('subject_detail', pk=pk)
    else:
        form = SubjectForm(instance=subject)
    return render(request, 'tracker/subject_edit.html', {'form': form, 'subject': subject})
 
 
@login_required
def subject_delete(request, pk):
    subject = get_object_or_404(Subject, pk=pk, user=request.user)
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if profile.role == 'student':
        return redirect('subject_detail', pk=pk)
    if request.method == 'POST':
        subject.is_active = False
        subject.save()
        messages.success(request, f'Subject "{subject.name}" deleted.')
        return redirect('subjects_list')
    return render(request, 'tracker/confirm_delete.html', {'object': subject, 'type': 'Subject'})
 
from django.shortcuts import redirect, get_object_or_404

def topic_create(request, subject_id):
    subject = get_object_or_404(Subject, pk=subject_id)
    if request.method == "POST":
        name = request.POST.get("name")
        if name:
            Topic.objects.create(
                subject=subject,
                name=name,
            )
    return redirect("subject_detail", pk=subject.id)


def topic_delete(request, pk):
    topic = get_object_or_404(Topic, pk=pk, subject__user=request.user)
    subject_pk = topic.subject.pk
    if request.method == 'POST':
        topic.delete()
        messages.success(request, 'Topic deleted.')
    return redirect('subject_detail', pk=subject_pk)


@login_required
def topic_update_status(request, pk):
    from .models import TopicCompletion
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if profile.role != 'student':
        return JsonResponse({'success': False, 'message': 'Only students can mark topics.'})
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'POST required.'})
    topic = get_object_or_404(Topic, pk=pk)
    subject = topic.subject
    total = subject.topics.count()
    already = TopicCompletion.objects.filter(student=request.user, topic=topic).exists()
    if not already:
        TopicCompletion.objects.create(student=request.user, topic=topic)
    completed = TopicCompletion.objects.filter(student=request.user, topic__subject=subject).count()
    progress = round((completed / total * 100) if total > 0 else 0)
    return JsonResponse({'success': True, 'status': 'completed', 'progress': progress, 'completed': completed, 'total': total}) 
 
@login_required
def goals_view(request):
    goals = Goal.objects.filter(user=request.user)
    form = GoalForm()
    context = {
        'goals': goals,
        'active_goals': goals.filter(status='active'),
        'completed_goals': goals.filter(status='completed'),
        'form': form,
    }
    return render(request, 'tracker/goals.html', context)
 
 
@login_required
def goal_create(request):
    if request.method == 'POST':
        form = GoalForm(request.POST)
        if form.is_valid():
            goal = form.save(commit=False)
            goal.user = request.user
            goal.save()
            messages.success(request, f'Goal "{goal.title}" created!')
            return redirect('goals')
    return redirect('goals')
 
 
@login_required
def goal_complete(request, pk):
    goal = get_object_or_404(Goal, pk=pk, user=request.user)
    goal.status = 'completed'
    goal.save()
    messages.success(request, f'Goal "{goal.title}" marked as completed! 🎉')
    return redirect('goals')
 
 
@login_required
def goal_delete(request, pk):
    goal = get_object_or_404(Goal, pk=pk, user=request.user)
    if request.method == 'POST':
        goal.delete()
        messages.success(request, 'Goal deleted.')
    return redirect('goals')
 
 
@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
 
    if request.method == 'POST':
 
        # ── Handle photo DELETE ──
        if request.POST.get('delete_photo'):
            if profile.avatar_photo:
                import os
                if os.path.isfile(profile.avatar_photo.path):
                    os.remove(profile.avatar_photo.path)
                profile.avatar_photo = None
                profile.save()
                messages.success(request, 'Profile photo removed.')
            return redirect('profile')
 
        # ── Handle photo UPLOAD (separate mini-form) ──
        if 'avatar_photo' in request.FILES:
            photo = request.FILES['avatar_photo']
            allowed_types = ['image/jpeg', 'image/png', 'image/webp', 'image/gif']
            if photo.content_type not in allowed_types:
                messages.error(request, 'Please upload a JPG, PNG, or WebP image.')
                return redirect('profile')
            if photo.size > 2 * 1024 * 1024:  # 2 MB limit
                messages.error(request, 'Photo must be under 2MB.')
                return redirect('profile')
            if profile.avatar_photo:
                import os
                try:
                    if os.path.isfile(profile.avatar_photo.path):
                        os.remove(profile.avatar_photo.path)
                except Exception:
                    pass
            profile.avatar_photo = photo
            profile.save()
            messages.success(request, 'Profile photo updated! 📸')
            return redirect('profile')
 
        # ── Handle main profile form ──
        form = UserProfileForm(request.POST, instance=profile)
        if form.is_valid():
            profile = form.save()
            user = request.user
            user.first_name = form.cleaned_data['first_name']
            user.last_name  = form.cleaned_data['last_name']
            user.email      = form.cleaned_data['email']
            user.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('profile')
    else:
        form = UserProfileForm(instance=profile)
 
    total_sessions = StudySession.objects.filter(user=request.user).count()
    total_minutes  = StudySession.objects.filter(user=request.user).aggregate(
        total=Sum('duration_minutes'))['total'] or 0
 
    context = {
        'form': form,
        'profile': profile,
        'total_sessions': total_sessions,
        'total_hours': round(total_minutes / 60, 1),
        'total_subjects': Subject.objects.filter(user=request.user, is_active=True).count(),
        'streak': calculate_streak(request.user),
    }
    return render(request, 'tracker/profile.html', context)
 
@login_required
def analytics(request):
    user = request.user

    # 🔹 Study sessions
    sessions = StudySession.objects.filter(user=user)

    total_sessions = sessions.count()

    total_minutes = sessions.aggregate(
        total=Sum('duration_minutes')
    )['total'] or 0

    total_hours = round(total_minutes / 60, 1)

    avg_session = round(total_minutes / total_sessions, 1) if total_sessions > 0 else 0

    # 🔹 Subjects
    total_subjects = Subject.objects.filter(
        is_active=True,
        user=user
    ).count()

    # 🔹 Topics
    total_topics = Topic.objects.filter(subject__user=user).count()
    completed_topics = TopicCompletion.objects.filter(topic__subject__user=user).values('topic').distinct().count()
    pending_topics = total_topics - completed_topics

    completion_percent = 0
    if total_topics > 0:
        completion_percent = int((completed_topics / total_topics) * 100)

     # 🔹 Subject progress data
    subjects  = Subject.objects.filter(
    user=user,
    is_active=True
)

    labels = []
    data = []

    for subject in subjects:
        total = Topic.objects.filter(subject=subject).count()
        completed = TopicCompletion.objects.filter(topic__subject=subject).values('topic').distinct().count()

        percent = int((completed / total) * 100) if total > 0 else 0

        labels.append(subject.name)
        data.append(percent)
    

       # 🔹 NEW COUNTS (correct place)
    total_goals = Goal.objects.filter(user=user).count()
    total_resources = Resource.objects.filter(teacher=user).count()
    total_feedback = Feedback.objects.filter(student=user).count()
    total_messages = DirectMessage.objects.filter(receiver=user).count()
        # 🔹 Context
    context = {
        'total_hours': total_hours,
        'total_sessions': total_sessions,
        'total_subjects': total_subjects,

        'total_topics': total_topics,
        'completed_topics': completed_topics,
        'pending_topics': pending_topics,

        'avg_session': avg_session,
        'streak': calculate_streak(user),
        'completion_percent': completion_percent,

        # charts
        'activity_labels': json.dumps(labels),
        'activity_data': json.dumps(data),

        # new cards
        'total_goals': total_goals,
        'total_resources': total_resources,
        'total_feedback': total_feedback,
        'total_messages': total_messages,
    }
    return render(request, 'tracker/analytics.html', context)
from django.http import HttpResponse
@login_required
def timetable(request):

    from .models import TimetableEntry
    from .forms import TimetableForm
    from django.utils import timezone

    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    # 🔹 Teacher vs Student logic
    if profile.role == 'teacher':
       entries = TimetableEntry.objects.filter(teacher=request.user)
    else:
      # student sees all timetable
      entries = TimetableEntry.objects.all()

    # 🔹 Build weekly grid
    days_list = [[] for _ in range(7)]
    for entry in entries:
      days_list[entry.day].append(entry)

    # 🔔 Find next upcoming class (today)
    now = timezone.localtime()
    current_day = now.weekday()
    current_time = now.time()

    from datetime import datetime

    next_class = None
    minutes_left = None

    today_entries = entries.filter(day=current_day).order_by('start_time')

    for e in today_entries:
       if e.start_time > current_time:
          next_class = e

          # calculate minutes
          now_dt = datetime.combine(now.date(), current_time)
          class_dt = datetime.combine(now.date(), e.start_time)

          diff = class_dt - now_dt
          minutes_left = int(diff.total_seconds() // 60)

          break

    today_entries = entries.filter(day=current_day).order_by('start_time')

    for e in today_entries:
       if e.start_time > current_time:
           next_class = e
           break

    # 🔹 Form (only used by teacher)
    form = TimetableForm(user=request.user)

    context = {
        'entries': entries,
        'days': days_list,
        'form': form,
        'profile': profile,
        'next_class': next_class,
        'day_names': ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'],
        'minutes_left': minutes_left,
    }

    return render(request, 'tracker/timetable.html', context)


@login_required
def download_timetable(request):
    entries = TimetableEntry.objects.all()

    response = HttpResponse(content_type='text/plain')
    response['Content-Disposition'] = 'attachment; filename="timetable.txt"'

    for e in entries:
        response.write(f"{e.get_day_display()} - {e.subject.name} - {e.start_time} - {e.end_time}\n")

    return response
 
 
@login_required
def timetable_create(request):
    from .models import TimetableEntry
    from .forms import TimetableForm
    if request.method == 'POST':
        form = TimetableForm(user=request.user, data=request.POST)
        if form.is_valid():
            entry = form.save(commit=False)
            entry.teacher = request.user
            entry.save()
            messages.success(request, 'Class added to timetable!')
    return redirect('timetable')
 
 
@login_required
def timetable_delete(request, pk):
    from .models import TimetableEntry
    entry = get_object_or_404(TimetableEntry, pk=pk, teacher=request.user) 
    if request.method == 'POST':
        entry.delete()
        messages.success(request, 'Entry deleted.')
    return redirect('timetable')
 
@login_required
def teacher_dashboard(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if profile.role != 'teacher':
        return redirect('dashboard')

    student_profiles = UserProfile.objects.filter(
        role='student'
    ).select_related('user')

    subjects = Subject.objects.filter(
        user=request.user,
        is_active=True
    )

    total_students = student_profiles.count()
    total_subjects = subjects.count()

    total_topics = Topic.objects.filter(
        subject__user=request.user
    ).count()

    completed_topics = Topic.objects.count()

    completion_rate = 0
    if total_topics > 0:
        completion_rate = int((completed_topics / total_topics) * 100)

    for subject in subjects:
        total = subject.topics.count()
        completed = subject.topics.count()
        

    context = {
        'profile': profile,
        'student_profiles': student_profiles,
        'subjects': subjects,
        'total_students': total_students,
        'total_subjects': total_subjects,
        'total_topics': total_topics,
        'completed_topics': completed_topics,
        'completion_rate': completion_rate,
    }

    return render(request, 'teacher/teacher_dashboard.html', context)

@login_required
def student_profile(request, student_id):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if profile.role != 'teacher':
        return redirect('dashboard')

    from django.contrib.auth.models import User as AuthUser
    student = get_object_or_404(AuthUser, pk=student_id)
    student_profile, _ = UserProfile.objects.get_or_create(user=student)

    # Progress stats
    total_topics = Topic.objects.filter(subject__user=request.user).count()
    completed_topics = TopicCompletion.objects.filter(
        student=student,
        topic__subject__user=request.user
    ).count()
    overall_progress = round((completed_topics / total_topics * 100) if total_topics > 0 else 0)

    # Recent study sessions
    recent_sessions = StudySession.objects.filter(
        user=student
    ).order_by('-date')[:5]

    # Goals
    goals = Goal.objects.filter(user=student).order_by('target_date')[:5]

    context = {
        'profile': profile,
        'student': student,
        'student_profile': student_profile,
        'total_topics': total_topics,
        'completed_topics': completed_topics,
        'overall_progress': overall_progress,
        'recent_sessions': recent_sessions,
        'goals': goals,
    }
    return render(request, 'tracker/student_profile_teacher.html', context)




@login_required
def student_progress(request, student_id):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if profile.role != 'teacher':
        return redirect('dashboard')

    from django.contrib.auth.models import User as AuthUser
    student = get_object_or_404(AuthUser, pk=student_id)
    student_profile, _ = UserProfile.objects.get_or_create(user=student)

    # Get all subjects that belong to the teacher (not the student)
    subjects = Subject.objects.filter(user=request.user, is_active=True)

    # For each subject, calculate how many topics this student completed
    subjects_data = []
    for subject in subjects:
        total = subject.topics.count()
        completed = TopicCompletion.objects.filter(
            student=student,
            topic__subject=subject
        ).count()
        percent = round((completed / total * 100) if total > 0 else 0)
        subjects_data.append({
            'subject': subject,
            'total': total,
            'completed': completed,
            'percent': percent,
        })

    # Overall totals
    total_topics = Topic.objects.filter(subject__user=request.user).count()
    completed_topics = TopicCompletion.objects.filter(
        student=student,
        topic__subject__user=request.user
    ).count()
    overall_progress = round((completed_topics / total_topics * 100) if total_topics > 0 else 0)

    context = {
        'profile': profile,
        'student': student,
        'student_profile': student_profile,
        'subjects_data': subjects_data,
        'total_topics': total_topics,
        'completed_topics': completed_topics,
        'overall_progress': overall_progress,
    }
    return render(request, 'tracker/student_progress.html', context) 
@login_required
def announcements(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    from .models import Announcement
    if request.method == 'POST' and profile.role == 'teacher':
        title = request.POST.get('title')
        content = request.POST.get('content')
        if title and content:
            ann = Announcement.objects.create(
                teacher=request.user, title=title, content=content
            )
            from django.core.mail import send_mail
            from django.contrib.auth.models import User as AuthUser
            student_emails = list(
                AuthUser.objects.filter(
                    profile__role='student'
                ).exclude(email='').values_list('email', flat=True)
            )
            if student_emails:
                send_mail(
                    subject=f'📢 New Announcement: {title}',
                    message=f'Your teacher {request.user.get_full_name() or request.user.username} posted:\n\n{content}\n\n— Syllabus Tracker',
                    from_email=None,
                    recipient_list=student_emails,
                    fail_silently=True,
                )
            messages.success(request, f'Announcement posted! Email sent to {len(student_emails)} students.')
        return redirect('announcements')
    all_announcements = Announcement.objects.all()
    context = {
        'profile': profile,
        'announcements': all_announcements,
    }
    return render(request, 'tracker/announcements.html', context)
 
 
@login_required
def announcement_delete(request, pk):
    from .models import Announcement
    ann = get_object_or_404(Announcement, pk=pk, teacher=request.user)
    if request.method == 'POST':
        ann.delete()
        messages.success(request, 'Announcement deleted.')
    return redirect('announcements')
 
 
@login_required
def inbox(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    from .models import DirectMessage
    from django.contrib.auth.models import User as AuthUser
    from django.db.models import Q
    if request.method == 'POST':
        receiver_id = request.POST.get('receiver_id')
        content = request.POST.get('content')
        if receiver_id and content:
            receiver = get_object_or_404(AuthUser, pk=receiver_id)
            DirectMessage.objects.create(sender=request.user, receiver=receiver, content=content)
            messages.success(request, 'Message sent!')
        return redirect('inbox')
    conversations = AuthUser.objects.filter(
        Q(sent_messages__receiver=request.user) |
        Q(received_messages__sender=request.user)
    ).distinct().exclude(pk=request.user.pk)
    if profile.role == 'student':
        contacts = AuthUser.objects.filter(profile__role='teacher')
    else:
        contacts = AuthUser.objects.filter(profile__role='student')
    context = {
        'profile': profile,
        'conversations': conversations,
        'contacts': contacts,
    }
    return render(request, 'tracker/inbox.html', context)
 
 
@login_required
def conversation(request, user_id):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    from .models import DirectMessage
    from django.contrib.auth.models import User as AuthUser
    from django.db.models import Q
    other_user = get_object_or_404(AuthUser, pk=user_id)
    if request.method == 'POST':
        content = request.POST.get('content')
        if content:
            DirectMessage.objects.create(sender=request.user, receiver=other_user, content=content)
        return redirect('conversation', user_id=user_id)
    msgs = DirectMessage.objects.filter(
        Q(sender=request.user, receiver=other_user) |
        Q(sender=other_user, receiver=request.user)
    )
    msgs.filter(receiver=request.user, is_read=False).update(is_read=True)
    context = {
        'profile': profile,
        'other_user': other_user,
        'messages': msgs,
    }
    return render(request, 'tracker/conversation.html', context)
 
 
 
# ─── SUBJECT REVIEW VIEWS ───
 
@login_required
def subject_review(request, subject_id):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    from .models import SubjectReview
    subject = get_object_or_404(Subject, pk=subject_id)
    if request.method == 'POST':
        rating = int(request.POST.get('rating', 5))
        review_text = request.POST.get('review', '')
        SubjectReview.objects.update_or_create(
            subject=subject,
            student=request.user,
            defaults={'rating': rating, 'review': review_text}
        )
        messages.success(request, 'Review submitted!')
        return redirect('subject_review', subject_id=subject_id)
    existing = SubjectReview.objects.filter(subject=subject, student=request.user).first()
    reviews = SubjectReview.objects.filter(subject=subject)
    return render(request, 'tracker/subject_reviews.html', {
        'profile': profile,
        'subject': subject,
        'existing': existing,
        'reviews': reviews,
    })
 
 
# ─── FEEDBACK / PRINCIPAL VIEWS ───
 
@login_required
def feedback_submit(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    from .models import Feedback
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        category = request.POST.get('category', 'complaint')
        priority = request.POST.get('priority', 'medium')
        is_anonymous = request.POST.get('is_anonymous') == 'on'
        if title and content:
            Feedback.objects.create(
                student=request.user,
                title=title,
                content=content,
                category=category,
                priority=priority,
                is_anonymous=is_anonymous,
            )
            messages.success(request, 'Your feedback has been submitted!')
        return redirect('feedback_submit')
    my_feedbacks = Feedback.objects.filter(student=request.user)
    return render(request, 'tracker/feedback.html', {
        'profile': profile,
        'my_feedbacks': my_feedbacks,
    })
 
 
@login_required
def principal_dashboard(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if profile.role != 'principal':
        return redirect('dashboard')
    from .models import Feedback
    from django.contrib.auth.models import User as AuthUser
 
    feedbacks = Feedback.objects.all()
 
    search = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    category_filter = request.GET.get('category', '')
    priority_filter = request.GET.get('priority', '')
 
    if search:
        feedbacks = feedbacks.filter(title__icontains=search)
    if status_filter:
        feedbacks = feedbacks.filter(status=status_filter)
    if category_filter:
        feedbacks = feedbacks.filter(category=category_filter)
    if priority_filter:
        feedbacks = feedbacks.filter(priority=priority_filter)
 
    all_feedbacks = Feedback.objects.all()
    pending = all_feedbacks.filter(status='pending').count()
    resolved = all_feedbacks.filter(status='resolved').count()
    urgent = all_feedbacks.filter(priority='urgent').count()
    total = all_feedbacks.count()
 
    students = AuthUser.objects.filter(profile__role='student')
    teachers = AuthUser.objects.filter(profile__role='teacher')
    
    now = datetime.now()
    current_time = now.time()
    current_day = now.weekday()

    timetable = TimetableEntry.objects.all()
    live_classes = []

    for t in timetable:
        if t.day == current_day and t.start_time <= current_time <= t.end_time:
            status = "Ongoing"
        else:
            status = "No class"

        live_classes.append({
            'class': t.teacher.username,
            'subject': t.subject.name,
            'teacher': t.teacher.username,
            'status': status
        })
 
    return render(request, 'tracker/principal_dashboard.html', {
        'profile': profile,
        'feedbacks': feedbacks,
        'pending': pending,
        'resolved': resolved,
        'urgent': urgent,
        'total': total,
        'students': students,
        'teachers': teachers,
        'search': search,
        'status_filter': status_filter,
        'category_filter': category_filter,
        'priority_filter': priority_filter,

         'live_classes': live_classes,
    })
 
 
@login_required
def feedback_respond(request, pk):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if profile.role != 'principal':
        return redirect('dashboard')
    from .models import Feedback
    feedback = get_object_or_404(Feedback, pk=pk)
    if request.method == 'POST':
        response = request.POST.get('response', '')
        status = request.POST.get('status', 'reviewed')
        feedback.response = response
        feedback.status = status
        feedback.save()
        messages.success(request, 'Response saved!')
    return redirect('principal_dashboard')
 
 
# ─── RESOURCE LIBRARY VIEWS ───
 
@login_required
def resource_library(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    from .models import Resource
    if profile.role == 'teacher':
        resources = Resource.objects.filter(teacher=request.user)
    else:
        resources = Resource.objects.all()
    subjects = Subject.objects.filter(user=request.user, is_active=True) if profile.role == 'teacher' else None
    context = {
        'profile': profile,
        'resources': resources,
        'subjects': subjects,
    }
    return render(request, 'tracker/resource_library.html', context)
 
 
@login_required
def resource_create(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if profile.role != 'teacher':
        return redirect('resource_library')
    from .models import Resource
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description', '')
        resource_type = request.POST.get('resource_type', 'note')
        subject_id = request.POST.get('subject')
        link = request.POST.get('link', '')
        content = request.POST.get('content', '')
        subject = Subject.objects.filter(pk=subject_id).first() if subject_id else None
        resource = Resource(
            teacher=request.user,
            title=title,
            description=description,
            resource_type=resource_type,
            subject=subject,
            link=link,
            content=content,
        )
        if 'file' in request.FILES:
            resource.file = request.FILES['file']
        resource.save()
        messages.success(request, f'Resource "{title}" uploaded!')
        return redirect('resource_library')
    return redirect('resource_library')
 
 
@login_required
def resource_delete(request, pk):
    from .models import Resource
    resource = get_object_or_404(Resource, pk=pk, teacher=request.user)
    if request.method == 'POST':
        resource.delete()
        messages.success(request, 'Resource deleted.')
    return redirect('resource_library')
 
 
# ─── PRINCIPAL MONITOR VIEWS ───
@login_required
def principal_monitor(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if profile.role != 'principal':
        return redirect('dashboard')
    from django.contrib.auth.models import User as AuthUser

    students = AuthUser.objects.filter(profile__role='student')
    teachers = AuthUser.objects.filter(profile__role='teacher')

    seven_days_ago = timezone.now().date() - timedelta(days=7)

    student_data = []
    inactive_students = []

    for s in students:
        total_topics = Topic.objects.filter(
            subject__is_active=True,
            subject__user__profile__role='teacher'
        ).count()
        completed = TopicCompletion.objects.filter(student=s).count()
        progress = round((completed / total_topics * 100) if total_topics > 0 else 0)
        sessions = StudySession.objects.filter(user=s).count()
        total_minutes = StudySession.objects.filter(user=s).aggregate(
            total=Sum('duration_minutes'))['total'] or 0

        last_session = StudySession.objects.filter(user=s).order_by('-date').first()
        is_inactive = not last_session or last_session.date < seven_days_ago

        if is_inactive:
            inactive_students.append(s)

        student_data.append({
            'user': s,
            'profile': s.profile,
            'total_subjects': Subject.objects.filter(is_active=True, user__profile__role='teacher').count(),
            'total_topics': total_topics,
            'completed_topics': completed,
            'progress': progress,
            'total_sessions': sessions,
            'total_hours': round(total_minutes / 60, 1),
            'is_inactive': is_inactive,
            'last_session': last_session,
        })

    teacher_data = []
    for t in teachers:
        total_subjects = Subject.objects.filter(user=t, is_active=True).count()
        total_topics = Topic.objects.filter(subject__user=t).count()
        total_announcements = t.announcements.count()
        total_resources = t.resources.count()
        teacher_data.append({
            'user': t,
            'profile': t.profile,
            'total_subjects': total_subjects,
            'total_topics': total_topics,
            'total_announcements': total_announcements,
            'total_resources': total_resources,
        })

    context = {
        'profile': profile,
        'student_data': student_data,
        'teacher_data': teacher_data,
        'total_students': students.count(),
        'total_teachers': teachers.count(),
        'inactive_students': inactive_students,
        'inactive_count': len(inactive_students),
        'view': request.GET.get('view', ''),
    }
    return render(request, 'tracker/principal_monitor.html', context)
# ─── STUDY GROUPS ───

@login_required
def study_groups(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    from .models import StudyGroup
    if profile.role == 'teacher':
        groups = StudyGroup.objects.filter(teacher=request.user)
    else:
        groups = StudyGroup.objects.filter(members=request.user)
    return render(request, 'tracker/study_groups.html', {
        'profile': profile,
        'groups': groups,
    })


@login_required
def study_group_create(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if profile.role != 'teacher':
        return redirect('study_groups')
    from .models import StudyGroup
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        color = request.POST.get('color', '#6366f1')
        subject_id = request.POST.get('subject')
        subject = Subject.objects.filter(pk=subject_id).first() if subject_id else None
        group = StudyGroup.objects.create(
            name=name,
            description=description,
            avatar_color=color,
            subject=subject,
            teacher=request.user,
        )
        group.members.add(request.user)
        messages.success(request, f'Group "{name}" created! Invite code: {group.invite_code}')
        return redirect('study_group_detail', pk=group.pk)
    return redirect('study_groups')


@login_required
def study_group_detail(request, pk):
    from .models import StudyGroup, GroupMessage
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    group = get_object_or_404(StudyGroup, pk=pk)
    if request.user not in group.members.all() and group.teacher != request.user:
        return redirect('study_groups')
    chat_messages = group.messages.filter(message_type='chat').select_related('sender')
    doubts = group.messages.filter(message_type='doubt').select_related('sender')
    files = group.messages.filter(message_type='file').select_related('sender')
    context = {
        'profile': profile,
        'group': group,
        'chat_messages': chat_messages,
        'doubts': doubts,
        'files': files,
        'members': group.members.all().select_related('profile'),
    }
    return render(request, 'tracker/study_group_detail.html', context)


@login_required
def study_group_send(request, pk):
    from .models import StudyGroup, GroupMessage
    group = get_object_or_404(StudyGroup, pk=pk)
    if request.user not in group.members.all():
        return redirect('study_groups')
    if request.method == 'POST':
        content = request.POST.get('content', '')
        msg_type = request.POST.get('message_type', 'chat')
        msg = GroupMessage(
            group=group,
            sender=request.user,
            content=content,
            message_type=msg_type,
        )
        if 'file' in request.FILES:
            f = request.FILES['file']
            msg.file = f
            msg.file_name = f.name
        msg.save()
    return redirect('study_group_detail', pk=pk)


@login_required
def study_group_join(request):
    from .models import StudyGroup
    if request.method == 'POST':
        code = request.POST.get('invite_code', '').strip().upper()
        group = StudyGroup.objects.filter(invite_code=code).first()
        if group:
            group.members.add(request.user)
            messages.success(request, f'Joined group "{group.name}"!')
            return redirect('study_group_detail', pk=group.pk)
        else:
            messages.error(request, 'Invalid invite code.')
    return redirect('study_groups')


@login_required
def study_group_edit(request, pk):
    from .models import StudyGroup
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    group = get_object_or_404(StudyGroup, pk=pk, teacher=request.user)
    if request.method == 'POST':
        group.name = request.POST.get('name', group.name)
        group.description = request.POST.get('description', group.description)
        group.avatar_color = request.POST.get('color', group.avatar_color)
        subject_id = request.POST.get('subject')
        if subject_id:
            group.subject = Subject.objects.filter(pk=subject_id).first()
        group.save()
        messages.success(request, 'Group updated!')
        return redirect('study_group_detail', pk=pk)
    return render(request, 'tracker/study_group_edit.html', {
        'profile': profile,
        'group': group,
        'subjects': Subject.objects.filter(user=request.user, is_active=True),
    })


@login_required
def study_group_add_member(request, pk):
    from .models import StudyGroup
    from django.contrib.auth.models import User as AuthUser
    group = get_object_or_404(StudyGroup, pk=pk, teacher=request.user)
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        user = AuthUser.objects.filter(username=username).first()
        if user:
            group.members.add(user)
            messages.success(request, f'{username} added to group!')
        else:
            messages.error(request, f'User "{username}" not found.')
    return redirect('study_group_detail', pk=pk)


@login_required
def study_group_resolve_doubt(request, pk, msg_pk):
    from .models import StudyGroup, GroupMessage
    group = get_object_or_404(StudyGroup, pk=pk, teacher=request.user)
    msg = get_object_or_404(GroupMessage, pk=msg_pk, group=group)
    msg.is_doubt_resolved = True
    msg.save()
    messages.success(request, 'Doubt marked as resolved!')
    return redirect('study_group_detail', pk=pk)


@login_required
def study_group_delete(request, pk):
    from .models import StudyGroup
    group = get_object_or_404(StudyGroup, pk=pk, teacher=request.user)
    if request.method == 'POST':
        group.delete()
        messages.success(request, 'Group deleted.')
        return redirect('study_groups')
    return redirect('study_group_detail', pk=pk)
    # ─── ACCOUNT SECURITY ───

@login_required
def account_security(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    return render(request, 'tracker/account_security.html', {'profile': profile})


@login_required
def change_password(request):
    from django.contrib.auth import update_session_auth_hash
    if request.method == 'POST':
        current_password = request.POST.get('current_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')

        if not request.user.check_password(current_password):
            messages.error(request, 'Current password is incorrect.')
            return redirect('account_security')

        if len(new_password) < 8:
            messages.error(request, 'New password must be at least 8 characters.')
            return redirect('account_security')

        if new_password != confirm_password:
            messages.error(request, 'New passwords do not match.')
            return redirect('account_security')

        request.user.set_password(new_password)
        request.user.save()
        update_session_auth_hash(request, request.user)
        messages.success(request, '✅ Password changed successfully!')
        return redirect('account_security')
    return redirect('account_security')


@login_required
def delete_account(request):
    if request.method == 'POST':
        password = request.POST.get('password')
        if not request.user.check_password(password):
            messages.error(request, 'Incorrect password. Account not deleted.')
            return redirect('account_security')
        user = request.user
        logout(request)
        user.delete()
        messages.success(request, 'Your account has been deleted.')
        return redirect('landing')
    return redirect('account_security')

from django.http import HttpResponse
from .models import Subject
@login_required
def save_pomodoro_session(request):
    if request.method == 'POST':
        import json
        data = json.loads(request.body)
        duration = data.get('duration', 25)
        StudySession.objects.create(
            user=request.user,
            duration_minutes=duration,
            session_type='pomodoro',
            date=timezone.now().date(),
        )
        return JsonResponse({'success': True})
    return JsonResponse({'success': False})

@login_required
def principal_student_profile(request, student_id):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if profile.role != 'principal':
        return redirect('dashboard')

    from django.contrib.auth.models import User as AuthUser
    student = get_object_or_404(AuthUser, pk=student_id)
    student_profile, _ = UserProfile.objects.get_or_create(user=student)

    subjects = Subject.objects.filter(
        is_active=True,
        user__profile__role='teacher'
    )

    subjects_data = []
    for subject in subjects:
        total = subject.topics.count()
        completed = TopicCompletion.objects.filter(
            student=student,
            topic__subject=subject
        ).count()
        percent = round((completed / total * 100) if total > 0 else 0)
        subjects_data.append({
            'subject': subject,
            'total': total,
            'completed': completed,
            'percent': percent,
        })

    total_topics = Topic.objects.filter(
        subject__in=subjects
    ).count()
    completed_topics = TopicCompletion.objects.filter(
        student=student
    ).count()
    overall_progress = round((completed_topics / total_topics * 100) if total_topics > 0 else 0)
    total_sessions = StudySession.objects.filter(user=student).count()
    total_minutes = StudySession.objects.filter(user=student).aggregate(
        total=Sum('duration_minutes'))['total'] or 0

    context = {
        'profile': profile,
        'student': student,
        'student_profile': student_profile,
        'subjects_data': subjects_data,
        'overall_progress': overall_progress,
        'completed_topics': completed_topics,
        'total_topics': total_topics,
        'total_sessions': total_sessions,
        'total_hours': round(total_minutes / 60, 1),
    }
    return render(request, 'tracker/principal_student_profile.html', context)

@login_required
def principal_notice(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if profile.role != 'principal':
        return redirect('dashboard')

    from .models import Announcement
    from django.core.mail import send_mail
    from django.contrib.auth.models import User as AuthUser

    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        if title and content:
            Announcement.objects.create(
                teacher=request.user,
                title=title,
                content=content
            )

            # Send email to all students and teachers
            recipient_emails = list(
                AuthUser.objects.filter(
                    profile__role__in=['student', 'teacher']
                ).exclude(email='').values_list('email', flat=True)
            )

            if recipient_emails:
                send_mail(
                    subject=f'📢 Notice: {title}',
                    message=f'Principal {request.user.get_full_name() or request.user.username} posted a notice:\n\n{content}\n\n— Syllabus Tracker',
                    from_email=None,
                    recipient_list=recipient_emails,
                    fail_silently=True,
                )
                messages.success(request, f'Notice posted! Email sent to {len(recipient_emails)} people.')
            else:
                messages.success(request, 'Notice posted!')

        return redirect('principal_notice')

    notices = Announcement.objects.filter(teacher=request.user)
    return render(request, 'tracker/principal_notice.html', {
        'profile': profile,
        'notices': notices,
    })
@login_required
def principal_notice_delete(request, pk):
    from .models import Announcement
    notice = get_object_or_404(Announcement, pk=pk, teacher=request.user)
    if request.method == 'POST':
        notice.delete()
        messages.success(request, 'Notice deleted.')
    return redirect('principal_notice')

@login_required
def subject_progress_api(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if profile.role != 'student':
        return JsonResponse({'data': []})

    subjects = Subject.objects.filter(is_active=True, user__profile__role='teacher')
    result = []
    for subject in subjects:
        total = subject.topics.count()
        completed = TopicCompletion.objects.filter(
            student=request.user,
            topic__subject=subject
        ).count()
        percent = round((completed / total * 100) if total > 0 else 0)
        result.append({
            'id': subject.pk,
            'completed': completed,
            'total': total,
            'percent': percent,
        })

    return JsonResponse({'data': result})

@login_required
def complete_focus_task(request, task_id):

    task = get_object_or_404(
        FocusTask,
        id=task_id,
        user=request.user
    )

    task.completed = True
    task.save()

    return JsonResponse({
        "success": True
    })