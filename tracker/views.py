from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Sum, Count, Q
from datetime import timedelta, date
import json
from datetime import datetime
from .models import TimetableEntry
 
from .models import UserProfile, Subject, Topic, StudySession, Goal
from .forms import (
    CustomSignUpForm, CustomLoginForm, UserProfileForm,
    SubjectForm, TopicForm, StudySessionForm, GoalForm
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
 
 
@login_required
def dashboard(request):
    user = request.user
    profile, _ = UserProfile.objects.get_or_create(user=user)
    if profile.role == 'teacher':
        return redirect('teacher_dashboard')
    if profile.role == 'principal':
        return redirect('principal_dashboard')
    subjects = Subject.objects.filter(user=user, is_active=True)
 
    total_subjects = subjects.count()
    total_topics = Topic.objects.filter(subject__user=user).count()
    completed_topics = Topic.objects.filter(subject__user=user, status='completed').count()
    overall_progress = round((completed_topics / total_topics * 100) if total_topics > 0 else 0)
 
    week_start = timezone.now().date() - timedelta(days=timezone.now().weekday())
    weekly_sessions = StudySession.objects.filter(user=user, date__gte=week_start)
    weekly_minutes = weekly_sessions.aggregate(total=Sum('duration_minutes'))['total'] or 0
    weekly_hours = round(weekly_minutes / 60, 1)
 
    month_start = timezone.now().date().replace(day=1)
    monthly_sessions = StudySession.objects.filter(user=user, date__gte=month_start)
    monthly_minutes = monthly_sessions.aggregate(total=Sum('duration_minutes'))['total'] or 0
    monthly_hours = round(monthly_minutes / 60, 1)
 
    recent_sessions = StudySession.objects.filter(user=user).select_related('subject', 'topic')[:5]
 
    active_goals = Goal.objects.filter(user=user, status='active')
    overdue_goals = [g for g in active_goals if g.is_overdue]
 
    in_progress_topics = Topic.objects.filter(
        subject__user=user, status='in_progress'
    ).select_related('subject')[:6]
 
    streak = calculate_streak(user)
    chart_data = get_weekly_chart_data(user) or {"labels": [], "data": []}
    profile, _ = UserProfile.objects.get_or_create(user=user)
 
    context = {
        'subjects': subjects,
        'total_subjects': total_subjects,
        'total_topics': total_topics,
        'completed_topics': completed_topics,
        'overall_progress': overall_progress,
        'weekly_hours': weekly_hours,
        'monthly_hours': monthly_hours,
        'recent_sessions': recent_sessions,
        'active_goals': active_goals,
        'overdue_goals': overdue_goals,
        'in_progress_topics': in_progress_topics,
        'streak': streak,
        'chart_data': json.dumps(chart_data if chart_data else {"labels": [], "data": []}),
        'profile': profile,
    }
    return render(request, 'tracker/dashboard.html', context)
 
 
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
    subjects = Subject.objects.filter(user=request.user, is_active=True)
    form = SubjectForm()
    return render(request, 'tracker/subjects.html', {'subjects': subjects, 'form': form})
 
 
@login_required
def subject_create(request):
    if request.method == 'POST':
        form = SubjectForm(request.POST)
        if form.is_valid():
            subject = form.save(commit=False)
            subject.user = request.user
            subject.save()
            messages.success(request, f'Subject "{subject.name}" created successfully!')
            return redirect('subject_detail', pk=subject.pk)
    return redirect('subjects_list')
 
 
@login_required
def subject_detail(request, pk):
    subject = get_object_or_404(Subject, pk=pk, user=request.user)
    topics = subject.topics.all()
    topic_form = TopicForm()
    session_form = StudySessionForm(user=request.user)
 
    sessions = StudySession.objects.filter(subject=subject)
    total_minutes = sessions.aggregate(total=Sum('duration_minutes'))['total'] or 0
 
    context = {
        'subject': subject,
        'topics': topics,
        'topic_form': topic_form,
        'session_form': session_form,
        'total_study_hours': round(total_minutes / 60, 1),
        'status_counts': {
            'not_started': topics.filter(status='not_started').count(),
            'in_progress': topics.filter(status='in_progress').count(),
            'completed': topics.filter(status='completed').count(),
            'revision': topics.filter(status='revision').count(),
        }
    }
    return render(request, 'tracker/subject_detail.html', context)
 
 
@login_required
def subject_edit(request, pk):
    subject = get_object_or_404(Subject, pk=pk, user=request.user)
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
    if request.method == 'POST':
        subject.is_active = False
        subject.save()
        messages.success(request, f'Subject "{subject.name}" deleted.')
        return redirect('subjects_list')
    return render(request, 'tracker/confirm_delete.html', {'object': subject, 'type': 'Subject'})
 
 
@login_required
def topic_create(request, subject_pk):
    subject = get_object_or_404(Subject, pk=subject_pk, user=request.user)
    if request.method == 'POST':
        form = TopicForm(request.POST)
        if form.is_valid():
            topic = form.save(commit=False)
            topic.subject = subject
            topic.order = subject.topics.count()
            topic.save()
            messages.success(request, f'Topic "{topic.name}" added!')
            return redirect('subject_detail', pk=subject_pk)
    return redirect('subject_detail', pk=subject_pk)
 
 
@login_required
def topic_update_status(request, pk):
    topic = get_object_or_404(Topic, pk=pk, subject__user=request.user)
    if request.method == 'POST':
        data = json.loads(request.body)
        new_status = data.get('status')
        if new_status in dict(Topic.STATUS_CHOICES):
            topic.status = new_status
            topic.save()
            return JsonResponse({
                'success': True,
                'progress': topic.subject.progress_percentage,
                'completed': topic.subject.completed_topics,
                'total': topic.subject.total_topics_count,
            })
    return JsonResponse({'success': False})
 
 
@login_required
def topic_delete(request, pk):
    topic = get_object_or_404(Topic, pk=pk, subject__user=request.user)
    subject_pk = topic.subject.pk
    if request.method == 'POST':
        topic.delete()
        messages.success(request, 'Topic deleted.')
    return redirect('subject_detail', pk=subject_pk)
 
 
@login_required
def study_sessions(request):
    sessions = StudySession.objects.filter(user=request.user).select_related('subject', 'topic')
    form = StudySessionForm(user=request.user)
    total_minutes = sessions.aggregate(total=Sum('duration_minutes'))['total'] or 0
    context = {
        'sessions': sessions[:20],
        'form': form,
        'total_hours': round(total_minutes / 60, 1),
        'total_sessions': sessions.count(),
    }
    return render(request, 'tracker/study_sessions.html', context)
 
 
@login_required
def session_create(request):
    if request.method == 'POST':
        form = StudySessionForm(user=request.user, data=request.POST)
        if form.is_valid():
            session = form.save(commit=False)
            session.user = request.user
            session.save()
            messages.success(request, f'Study session logged! {session.duration_hours}h recorded.')
            return redirect('study_sessions')
    return redirect('study_sessions')
 
 
@login_required
def session_delete(request, pk):
    session = get_object_or_404(StudySession, pk=pk, user=request.user)
    if request.method == 'POST':
        session.delete()
        messages.success(request, 'Session deleted.')
    return redirect('study_sessions')
 
 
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
    subjects = Subject.objects.filter(user=user, is_active=True)
 
    monthly_data = []
    for i in range(5, -1, -1):
        month_start = (timezone.now().date().replace(day=1) - timedelta(days=30 * i))
        month_end = (month_start.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
        minutes = StudySession.objects.filter(
            user=user, date__gte=month_start, date__lte=month_end
        ).aggregate(total=Sum('duration_minutes'))['total'] or 0
        monthly_data.append({
            'month': month_start.strftime('%b'),
            'hours': round(minutes / 60, 1)
        })
 
    topic_stats = {
        'not_started': Topic.objects.filter(subject__user=user, status='not_started').count(),
        'in_progress': Topic.objects.filter(subject__user=user, status='in_progress').count(),
        'completed': Topic.objects.filter(subject__user=user, status='completed').count(),
        'revision': Topic.objects.filter(subject__user=user, status='revision').count(),
    }
 
    context = {
        'subjects': subjects,
        'monthly_data': json.dumps(monthly_data),
        'topic_stats': json.dumps(topic_stats),
        'streak': calculate_streak(user),
    }
    return render(request, 'tracker/analytics.html', context)
 
 
@login_required
def timetable(request):
    from .models import TimetableEntry
    from .forms import TimetableForm
    entries = TimetableEntry.objects.filter(user=request.user)
    days_list = [[] for _ in range(7)]
    for entry in entries:
        days_list[entry.day].append(entry)
    form = TimetableForm(user=request.user)
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    context = {
        'entries': entries,
        'days': days_list,
        'form': form,
        'profile': profile,
        'day_names': ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'],
    }
    return render(request, 'tracker/timetable.html', context)
 
 
@login_required
def timetable_create(request):
    from .models import TimetableEntry
    from .forms import TimetableForm
    if request.method == 'POST':
        form = TimetableForm(user=request.user, data=request.POST)
        if form.is_valid():
            entry = form.save(commit=False)
            entry.user = request.user
            entry.save()
            messages.success(request, 'Class added to timetable!')
    return redirect('timetable')
 
 
@login_required
def timetable_delete(request, pk):
    from .models import TimetableEntry
    entry = get_object_or_404(TimetableEntry, pk=pk, user=request.user)
    if request.method == 'POST':
        entry.delete()
        messages.success(request, 'Entry deleted.')
    return redirect('timetable')
 
 
@login_required
def topic_notes(request, topic_pk):
    from .models import TopicNote
    from .forms import TopicNoteForm
    topic = get_object_or_404(Topic, pk=topic_pk, subject__user=request.user)
    notes = TopicNote.objects.filter(topic=topic)
    form = TopicNoteForm()
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    context = {
        'topic': topic,
        'notes': notes,
        'form': form,
        'profile': profile,
    }
    return render(request, 'tracker/topic_notes.html', context)
 
 
@login_required
def topic_note_create(request, topic_pk):
    from .models import TopicNote
    from .forms import TopicNoteForm
    topic = get_object_or_404(Topic, pk=topic_pk, subject__user=request.user)
    if request.method == 'POST':
        form = TopicNoteForm(request.POST)
        if form.is_valid():
            note = form.save(commit=False)
            note.topic = topic
            note.user = request.user
            note.save()
            messages.success(request, 'Note saved!')
    return redirect('topic_notes', topic_pk=topic_pk)
 
 
@login_required
def topic_note_delete(request, pk):
    from .models import TopicNote
    note = get_object_or_404(TopicNote, pk=pk, user=request.user)
    topic_pk = note.topic.pk
    if request.method == 'POST':
        note.delete()
        messages.success(request, 'Note deleted.')
    return redirect('topic_notes', topic_pk=topic_pk)
 
 
@login_required
def teacher_dashboard(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if profile.role != 'teacher':
        return redirect('dashboard')
    student_profiles = UserProfile.objects.filter(role='student').select_related('user')
    subjects = Subject.objects.filter(user=request.user, is_active=True)
    total_students = student_profiles.count()
    total_subjects = subjects.count()
    total_topics = Topic.objects.filter(subject__user=request.user).count()
    completed_topics = Topic.objects.filter(subject__user=request.user, status='completed').count()
    context = {
        'profile': profile,
        'student_profiles': student_profiles,
        'subjects': subjects,
        'total_students': total_students,
        'total_subjects': total_subjects,
        'total_topics': total_topics,
        'completed_topics': completed_topics,
    }
    return render(request, 'tracker/teacher_dashboard.html', context)
 
 
@login_required
def student_progress(request, student_id):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if profile.role != 'teacher':
        return redirect('dashboard')
    from django.contrib.auth.models import User as AuthUser
    student = get_object_or_404(AuthUser, pk=student_id)
    student_profile, _ = UserProfile.objects.get_or_create(user=student)
    subjects = Subject.objects.filter(user=student, is_active=True)
    total_topics = Topic.objects.filter(subject__user=student).count()
    completed_topics = Topic.objects.filter(subject__user=student, status='completed').count()
    overall_progress = round((completed_topics / total_topics * 100) if total_topics > 0 else 0)
    context = {
        'profile': profile,
        'student': student,
        'student_profile': student_profile,
        'subjects': subjects,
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
 
 
@login_required
def leaderboard(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    student_profiles = UserProfile.objects.filter(role='student').select_related('user')
    leaderboard_data = []
    for sp in student_profiles:
        total_topics = Topic.objects.filter(subject__user=sp.user).count()
        completed_topics = Topic.objects.filter(subject__user=sp.user, status='completed').count()
        total_subjects = Subject.objects.filter(user=sp.user, is_active=True).count()
        progress = round((completed_topics / total_topics * 100) if total_topics > 0 else 0)
        leaderboard_data.append({
            'profile': sp,
            'user': sp.user,
            'progress': progress,
            'completed_topics': completed_topics,
            'total_topics': total_topics,
            'total_subjects': total_subjects,
        })
    leaderboard_data.sort(key=lambda x: x['progress'], reverse=True)
    context = {
        'profile': profile,
        'leaderboard': leaderboard_data,
    }
    return render(request, 'tracker/leaderboard.html', context)
 
 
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
            'class': t.user.username,
            'subject': t.subject.name,
            'teacher': t.user.username,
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
 
    student_data = []
    for s in students:
        total_topics = Topic.objects.filter(subject__user=s).count()
        completed = Topic.objects.filter(subject__user=s, status='completed').count()
        progress = round((completed / total_topics * 100) if total_topics > 0 else 0)
        sessions = StudySession.objects.filter(user=s).count()
        total_minutes = StudySession.objects.filter(user=s).aggregate(
            total=Sum('duration_minutes'))['total'] or 0
        student_data.append({
            'user': s,
            'profile': s.profile,
            'total_subjects': Subject.objects.filter(user=s, is_active=True).count(),
            'total_topics': total_topics,
            'completed_topics': completed,
            'progress': progress,
            'total_sessions': sessions,
            'total_hours': round(total_minutes / 60, 1),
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

# ─── TO-DO LIST ───

@login_required
def todo_list(request):
    from .models import TodoItem
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    today = timezone.now().date()
    todos = TodoItem.objects.filter(user=request.user, date=today)
    subjects = Subject.objects.filter(user=request.user, is_active=True)
    context = {
        'profile': profile,
        'todos': todos,
        'subjects': subjects,
        'today': today,
        'pending_count': todos.filter(is_completed=False).count(),
        'completed_count': todos.filter(is_completed=True).count(),
    }
    return render(request, 'tracker/todo.html', context)


@login_required
def todo_create(request):
    from .models import TodoItem
    if request.method == 'POST':
        title = request.POST.get('title')
        priority = request.POST.get('priority', 'medium')
        due_time = request.POST.get('due_time') or None
        subject_id = request.POST.get('subject')
        subject = Subject.objects.filter(pk=subject_id).first() if subject_id else None
        if title:
            TodoItem.objects.create(
                user=request.user,
                title=title,
                priority=priority,
                due_time=due_time,
                subject=subject,
                date=timezone.now().date(),
            )
            messages.success(request, 'Task added!')
    return redirect('todo_list')


@login_required
def todo_toggle(request, pk):
    from .models import TodoItem
    todo = get_object_or_404(TodoItem, pk=pk, user=request.user)
    if request.method == 'POST':
        todo.is_completed = not todo.is_completed
        todo.save()
        return JsonResponse({'success': True, 'completed': todo.is_completed})
    return JsonResponse({'success': False})


@login_required
def todo_delete(request, pk):
    from .models import TodoItem
    todo = get_object_or_404(TodoItem, pk=pk, user=request.user)
    if request.method == 'POST':
        todo.delete()
        messages.success(request, 'Task deleted.')
    return redirect('todo_list')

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