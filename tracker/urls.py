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
    path('subjects/<int:pk>/notes/', views.subject_notes, name='subject_notes'),

    # Topics
    path('subjects/<int:subject_id>/topics/create/', views.topic_create, name='topic_create'),
    path('topics/<int:pk>/status/', views.topic_update_status, name='topic_update_status'),
    path('topics/<int:pk>/delete/', views.topic_delete, name='topic_delete'),
    path('topics/<int:topic_pk>/download/', views.download_notes, name='download_notes'),
    path('subjects/<int:pk>/download-all/', views.download_all_notes, name='download_all_notes'),

    
    # Goals
    path('goals/', views.goals_view, name='goals'),
    path('goals/create/', views.goal_create, name='goal_create'),
    path('goals/<int:pk>/complete/', views.goal_complete, name='goal_complete'),
    path('goals/<int:pk>/delete/', views.goal_delete, name='goal_delete'),
    path('save-pomodoro/', views.save_pomodoro_session, name='save_pomodoro'),

    # Profile
    path('profile/', views.profile_view, name='profile'),
    
    

    # Timetable
    path('timetable/', views.timetable, name='timetable'),
    path('timetable/create/', views.timetable_create, name='timetable_create'),
    path('timetable/<int:pk>/delete/', views.timetable_delete, name='timetable_delete'),
    path('timetable/download/', views.download_timetable, name='download_timetable'),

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
    path('principal/student/<int:student_id>/', views.principal_student_profile, name='principal_student_profile'),
    path('principal/notice/', views.principal_notice, name='principal_notice'),
    path('principal/notice/<int:pk>/delete/', views.principal_notice_delete, name='principal_notice_delete'),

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


    # Account Security
    path('security/', views.account_security, name='account_security'),
    path('security/change-password/', views.change_password, name='change_password'),
    path('security/delete-account/', views.delete_account, name='delete_account'),
]