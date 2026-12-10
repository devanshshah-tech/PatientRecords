from django.urls import path

from . import workspace_views as views
from . import workspace_drive_views as drive
from . import views as records


urlpatterns = [
    path('workspaces/', views.workspace_list, name='workspace_list'),
    path('workspaces/invitations/<uuid:invitation_id>/', views.accept_hospital_invitation, name='accept_hospital_invitation'),
    path('workspaces/drive/callback/', drive.hospital_drive_callback, name='hospital_drive_callback'),
    path('platform/hospitals/', views.platform_hospitals, name='platform_hospitals'),
    path('platform/enroll/', views.enroll_platform_admin, name='enroll_platform_admin'),
    path('platform/hospitals/<uuid:hospital_id>/', views.platform_hospital_access, name='platform_hospital_access'),
    path('workspaces/<uuid:hospital_id>/', views.hospital_home, name='hospital_home'),
    path('workspaces/<uuid:hospital_id>/logo/', views.hospital_logo, name='hospital_logo'),
    path('workspaces/<uuid:hospital_id>/settings/', views.hospital_settings, name='hospital_settings'),
    path('workspaces/<uuid:hospital_id>/drive/', drive.hospital_drive_settings, name='hospital_drive_settings'),
    path('workspaces/<uuid:hospital_id>/drive/connect/', drive.begin_drive_connection, name='begin_drive_connection'),
    path('workspaces/<uuid:hospital_id>/staff/', views.hospital_staff, name='hospital_staff'),
    path('workspaces/<uuid:hospital_id>/staff/<int:member_id>/', views.hospital_staff_edit, name='hospital_staff_edit'),
    path('workspaces/<uuid:hospital_id>/invitations/<uuid:invitation_id>/revoke/',
         views.revoke_hospital_invitation, name='revoke_hospital_invitation'),
    path('workspaces/<uuid:hospital_id>/events/', views.hospital_events, name='hospital_events'),
    path('workspaces/<uuid:hospital_id>/events/new/', views.add_hospital_event, name='add_hospital_event'),
    path('workspaces/<uuid:hospital_id>/events/<int:event_id>/edit/',
         views.edit_hospital_event, name='edit_hospital_event'),
    path('workspaces/<uuid:hospital_id>/events/<int:event_id>/archive/',
         views.archive_hospital_event, name='archive_hospital_event'),
    path('workspaces/<uuid:hospital_id>/sites/new/', views.add_hospital_site, name='add_hospital_site'),
    path('workspaces/<uuid:hospital_id>/assignments/new/', views.add_hospital_assignment, name='add_hospital_assignment'),
    path('workspaces/<uuid:hospital_id>/assignments/<int:assignment_id>/end/',
         views.end_hospital_assignment, name='end_hospital_assignment'),
    path('workspaces/<uuid:hospital_id>/doctor/', records.doctor_search, name='workspace_doctor_search'),
    path('workspaces/<uuid:hospital_id>/doctor/recent/', records.recent_visits, name='workspace_recent_visits'),
    path('workspaces/<uuid:hospital_id>/doctor/compare/', records.comparison, name='workspace_comparison'),
    path('workspaces/<uuid:hospital_id>/doctor/visits/<int:visit_id>/', records.visit_detail, name='workspace_visit_detail'),
    path('workspaces/<uuid:hospital_id>/doctor/visits/<int:visit_id>/shares/',
         views.share_hospital_visit, name='share_hospital_visit'),
    path('workspaces/<uuid:hospital_id>/doctor/visits/<int:visit_id>/shares/<int:grant_id>/revoke/',
         views.revoke_visit_grant, name='revoke_visit_grant'),
    path('workspaces/<uuid:hospital_id>/photos/<uuid:photo_id>/', records.private_photo, name='workspace_private_photo'),
    path('workspaces/<uuid:hospital_id>/photos/<uuid:photo_id>/thumbnail/', records.private_photo,
         {'thumbnail': True}, name='workspace_private_thumbnail'),
    path('workspaces/<uuid:hospital_id>/submit-patient-details/', records.submit_patient_details,
         name='workspace_submit_patient_details'),
    path('workspaces/<uuid:hospital_id>/submit-patient-details/saved/<uuid:submission_id>/',
         records.submission_success, name='workspace_submission_success'),
]
