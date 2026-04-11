from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import uuid
 
 
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    bio = models.TextField(blank=True)
    institution = models.CharField(max_length=200, blank=True)
    course = models.CharField(max_length=200, blank=True)
    semester = models.CharField(max_length=50, blank=True)
    avatar_color = models.CharField(max_length=7, default='#6366f1')
    # ── NEW: profile photo field ──
    avatar_photo = models.ImageField(
        upload_to='avatars/',
        null=True,
        blank=True,
        help_text='Upload a profile photo (JPG, PNG, max 2MB)'
    )
    study_goal_hours = models.PositiveIntegerField(default=6)
    ROLE_CHOICES = [
        ('student', 'Student'),
        ('teacher', 'Teacher'),
        ('principal', 'Principal'),
    ]
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='student')
    created_at = models.DateTimeField(auto_now_add=True)
 
    def __str__(self):
        return f"{self.user.username}'s Profile"
 
    def get_initials(self):
        first = self.user.first_name[0] if self.user.first_name else ''
        last = self.user.last_name[0] if self.user.last_name else ''
        if first and last:
            return f"{first}{last}".upper()
        return self.user.username[:2].upper()
 
    @property
    def has_photo(self):
        """True if user has uploaded a real photo."""
        return bool(self.avatar_photo)
 
 
class Subject(models.Model):
    COLOR_CHOICES = [
        ('#6366f1', 'Indigo'),
        ('#8b5cf6', 'Violet'),
        ('#ec4899', 'Pink'),
        ('#ef4444', 'Red'),
        ('#f97316', 'Orange'),
        ('#eab308', 'Yellow'),
        ('#22c55e', 'Green'),
        ('#06b6d4', 'Cyan'),
        ('#3b82f6', 'Blue'),
        ('#14b8a6', 'Teal'),
    ]
 
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subjects')
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=20, blank=True)
    description = models.TextField(blank=True)
    color = models.CharField(max_length=7, choices=COLOR_CHOICES, default='#6366f1')
    total_topics = models.PositiveIntegerField(default=0)
    target_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
 
    class Meta:
        ordering = ['-created_at']
 
    def __str__(self):
        return f"{self.name} ({self.user.username})"
 
    @property
    def completed_topics(self):
        return self.topics.filter(status='completed').count()
 
    @property
    def in_progress_topics(self):
        return self.topics.filter(status='in_progress').count()
 
    @property
    def progress_percentage(self):
        total = self.topics.count()
        if total == 0:
            return 0
        completed = self.topics.filter(status='completed').count()
        return round((completed / total) * 100)
 
    @property
    def total_topics_count(self):
        return self.topics.count()
 
    @property
    def days_until_target(self):
        if self.target_date:
            delta = self.target_date - timezone.now().date()
            return delta.days
        return None
 
    @property
    def status_label(self):
        pct = self.progress_percentage
        if pct == 100:
            return 'Completed'
        elif pct >= 70:
            return 'On Track'
        elif pct >= 30:
            return 'In Progress'
        else:
            return 'Just Started'
 
    @property
    def average_rating(self):
        reviews = self.reviews.all()
        if not reviews:
            return 0
        return round(sum(r.rating for r in reviews) / reviews.count(), 1)
 
 
class Topic(models.Model):
    STATUS_CHOICES = [
        ('not_started', 'Not Started'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('revision', 'Needs Revision'),
    ]
 
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
    ]
 
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='topics')
    name = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='not_started')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    estimated_hours = models.DecimalField(max_digits=4, decimal_places=1, default=1.0)
    actual_hours = models.DecimalField(max_digits=4, decimal_places=1, default=0.0)
    notes = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
 
    class Meta:
        ordering = ['order', 'created_at']
 
    def __str__(self):
        return self.name
 
    def save(self, *args, **kwargs):
        if self.status == 'completed' and not self.completed_at:
            self.completed_at = timezone.now()
        elif self.status != 'completed':
            self.completed_at = None
        super().save(*args, **kwargs)
 
 
class StudySession(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='study_sessions')
    subject = models.ForeignKey(Subject, on_delete=models.SET_NULL, null=True, related_name='sessions')
    topic = models.ForeignKey(Topic, on_delete=models.SET_NULL, null=True, blank=True, related_name='sessions')
    duration_minutes = models.PositiveIntegerField(default=0)
    notes = models.TextField(blank=True)
    date = models.DateField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
 
    class Meta:
        ordering = ['-date', '-created_at']
 
    def __str__(self):
        return f"{self.user.username} - {self.subject} - {self.date}"
 
    @property
    def duration_hours(self):
        return round(self.duration_minutes / 60, 1)
 
 
class Goal(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('abandoned', 'Abandoned'),
    ]
 
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='goals')
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    target_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    created_at = models.DateTimeField(auto_now_add=True)
 
    class Meta:
        ordering = ['target_date']
 
    def __str__(self):
        return self.title
 
    @property
    def is_overdue(self):
        return self.target_date < timezone.now().date() and self.status == 'active'
 
 
class TimetableEntry(models.Model):
    DAY_CHOICES = [
        (0, 'Monday'),
        (1, 'Tuesday'),
        (2, 'Wednesday'),
        (3, 'Thursday'),
        (4, 'Friday'),
        (5, 'Saturday'),
        (6, 'Sunday'),
    ]
 
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='timetable')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='timetable')
    day = models.IntegerField(choices=DAY_CHOICES)
    start_time = models.TimeField()
    end_time = models.TimeField()
    room = models.CharField(max_length=100, blank=True)
    notes = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
 
    class Meta:
        ordering = ['day', 'start_time']
 
    def __str__(self):
        return f"{self.subject.name} — {self.get_day_display()} {self.start_time}"
 
 
class TopicNote(models.Model):
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name='topic_notes')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='topic_notes')
    title = models.CharField(max_length=200, blank=True)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
 
    class Meta:
        ordering = ['-created_at']
 
    def __str__(self):
        return f"Note — {self.topic.name}"
 
 
class Announcement(models.Model):
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='announcements')
    title = models.CharField(max_length=200)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
 
    class Meta:
        ordering = ['-created_at']
 
    def __str__(self):
        return self.title
 
 
class DirectMessage(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    content = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
 
    class Meta:
        ordering = ['created_at']
 
    def __str__(self):
        return f"{self.sender} → {self.receiver}"
 
 
class SubjectReview(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='reviews')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    rating = models.PositiveIntegerField(default=5)
    review = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
 
    class Meta:
        unique_together = ('subject', 'student')
        ordering = ['-created_at']
 
    def __str__(self):
        return f"{self.student.username} — {self.subject.name}"
 
 
class Feedback(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('reviewed', 'Reviewed'),
        ('resolved', 'Resolved'),
    ]
    CATEGORY_CHOICES = [
        ('complaint', 'Complaint'),
        ('suggestion', 'Suggestion'),
        ('appreciation', 'Appreciation'),
        ('other', 'Other'),
    ]
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('urgent', 'Urgent'),
    ]
 
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='feedbacks')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='complaint')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    title = models.CharField(max_length=200)
    content = models.TextField()
    is_anonymous = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    response = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
 
    class Meta:
        ordering = ['-created_at']
 
    def __str__(self):
        return self.title
 
 
class Resource(models.Model):
    RESOURCE_TYPES = [
        ('pdf', 'PDF'),
        ('link', 'Link'),
        ('note', 'Note'),
        ('video', 'Video'),
    ]
 
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='resources')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='resources', null=True, blank=True)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    resource_type = models.CharField(max_length=10, choices=RESOURCE_TYPES, default='note')
    file = models.FileField(upload_to='resources/', null=True, blank=True)
    link = models.URLField(blank=True)
    content = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
 
    class Meta:
        ordering = ['-created_at']
 
    def __str__(self):
        return self.title
    
    import uuid

class StudyGroup(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    subject = models.ForeignKey(Subject, on_delete=models.SET_NULL, null=True, blank=True, related_name='study_groups')
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_groups')
    members = models.ManyToManyField(User, related_name='study_groups', blank=True)
    invite_code = models.CharField(max_length=10, unique=True, blank=True)
    avatar_color = models.CharField(max_length=7, default='#6366f1')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.invite_code:
            self.invite_code = uuid.uuid4().hex[:8].upper()
        super().save(*args, **kwargs)

    @property
    def member_count(self):
        return self.members.count()


class GroupMessage(models.Model):
    MESSAGE_TYPES = [
        ('chat', 'Chat'),
        ('doubt', 'Doubt'),
        ('file', 'File'),
    ]
    group = models.ForeignKey(StudyGroup, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='group_messages')
    content = models.TextField(blank=True)
    message_type = models.CharField(max_length=10, choices=MESSAGE_TYPES, default='chat')
    file = models.FileField(upload_to='group_files/', null=True, blank=True)
    file_name = models.CharField(max_length=200, blank=True)
    is_doubt_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"{self.sender.username} in {self.group.name}"

    @property
    def is_image(self):
        if self.file:
            name = self.file.name.lower()
            return any(name.endswith(ext) for ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp'])
        return False

    @property
    @property
    def is_pdf(self):
        if self.file:
            return self.file.name.lower().endswith('.pdf')
        return False


class TodoItem(models.Model):
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='todos')
    title = models.CharField(max_length=300)
    subject = models.ForeignKey(Subject, on_delete=models.SET_NULL, null=True, blank=True, related_name='todos')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    due_time = models.TimeField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)
    date = models.DateField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['is_completed', 'priority', 'due_time']

    def __str__(self):
        return self.title