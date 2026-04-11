from django.urls import path
from . import views

urlpatterns = [
    # Auth
    path('', views.landing, name='landing'),
    path('signup/', views.signup_view, name='signup'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),

    # Subjects
    path('subjects/', views.subjects_list, name='subjects_list'),
    path('subjects/create/', views.subject_create, name='subject_create'),
    path('subjects/<int:pk>/', views.subject_detail, name='subject_detail'),
    path('subjects/<int:pk>/edit/', views.subject_edit, name='subject_edit'),
    path('subjects/<int:pk>/delete/', views.subject_delete, name='subject_delete'),
    path('subjects/<int:subject_id>/review/', views.subject_review, name='subject_review'),

    # Topics
    path('subjects/<int:subject_pk>/topics/create/', views.topic_create, name='topic_create'),
    path('topics/<int:pk>/status/', views.topic_update_status, name='topic_update_status'),
    path('topics/<int:pk>/delete/', views.topic_delete, name='topic_delete'),

    # Study Sessions
    path('sessions/', views.study_sessions, name='study_sessions'),
    path('sessions/create/', views.session_create, name='session_create'),
    path('sessions/<int:pk>/delete/', views.session_delete, name='session_delete'),

    # Goals
    path('goals/', views.goals_view, name='goals'),
    path('goals/create/', views.goal_create, name='goal_create'),
    path('goals/<int:pk>/complete/', views.goal_complete, name='goal_complete'),
    path('goals/<int:pk>/delete/', views.goal_delete, name='goal_delete'),

    # Profile & Analytics
    path('profile/', views.profile_view, name='profile'),
    path('analytics/', views.analytics, name='analytics'),

    # Timetable
    path('timetable/', views.timetable, name='timetable'),
    path('timetable/create/', views.timetable_create, name='timetable_create'),
    path('timetable/<int:pk>/delete/', views.timetable_delete, name='timetable_delete'),

    # Topic Notes
    path('topics/<int:topic_pk>/notes/', views.topic_notes, name='topic_notes'),
    path('topics/<int:topic_pk>/notes/create/', views.topic_note_create, name='topic_note_create'),
    path('notes/<int:pk>/delete/', views.topic_note_delete, name='topic_note_delete'),

    # Teacher
    path('teacher/', views.teacher_dashboard, name='teacher_dashboard'),
    path('teacher/student/<int:student_id>/', views.student_progress, name='student_progress'),

    # Announcements
    path('announcements/', views.announcements, name='announcements'),
    path('announcements/<int:pk>/delete/', views.announcement_delete, name='announcement_delete'),

    # Inbox / DM
    path('inbox/', views.inbox, name='inbox'),
    path('inbox/<int:user_id>/', views.conversation, name='conversation'),

    # Leaderboard
    path('leaderboard/', views.leaderboard, name='leaderboard'),

    # Feedback
    path('feedback/', views.feedback_submit, name='feedback_submit'),
    path('feedback/<int:pk>/respond/', views.feedback_respond, name='feedback_respond'),

    # Principal
    path('principal/', views.principal_dashboard, name='principal_dashboard'),

    # Resource Library
    path('resources/', views.resource_library, name='resource_library'),
    path('resources/create/', views.resource_create, name='resource_create'),
    path('resources/<int:pk>/delete/', views.resource_delete, name='resource_delete'),

    # Principal Monitor
    path('principal/monitor/', views.principal_monitor, name='principal_monitor'),

    # Study Groups
    path('groups/', views.study_groups, name='study_groups'),
    path('groups/create/', views.study_group_create, name='study_group_create'),
    path('groups/join/', views.study_group_join, name='study_group_join'),
    path('groups/<int:pk>/', views.study_group_detail, name='study_group_detail'),
    path('groups/<int:pk>/send/', views.study_group_send, name='study_group_send'),
    path('groups/<int:pk>/edit/', views.study_group_edit, name='study_group_edit'),
    path('groups/<int:pk>/add-member/', views.study_group_add_member, name='study_group_add_member'),
    path('groups/<int:pk>/delete/', views.study_group_delete, name='study_group_delete'),
    path('groups/<int:pk>/resolve/<int:msg_pk>/', views.study_group_resolve_doubt, name='study_group_resolve_doubt'),

    # To-Do List
    path('todo/', views.todo_list, name='todo_list'),
    path('todo/create/', views.todo_create, name='todo_create'),
    path('todo/<int:pk>/toggle/', views.todo_toggle, name='todo_toggle'),
    path('todo/<int:pk>/delete/', views.todo_delete, name='todo_delete'),

    # Account Security
    path('security/', views.account_security, name='account_security'),
    path('security/change-password/', views.change_password, name='change_password'),
    path('security/delete-account/', views.delete_account, name='delete_account'),
]