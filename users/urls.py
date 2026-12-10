from django.urls import include, path
from . import views

urlpatterns = [
    path('', include('users.workspace_urls')),
    path('privacy/', views.privacy_policy, name='privacy_policy'),
    path('health/', views.health, name='health'),
    path('', views.index, name='index'),
    path('access-denied/', views.access_denied, name='access_denied'),
    path('submit-patient-details/', views.submit_patient_details, name='submit_patient_details'),
    path('submit-patient-details/saved/<uuid:submission_id>/', views.submission_success, name='submission_success'),
    path('doctor/compare/', views.comparison, name='comparison'),
    path('doctor/recent/', views.recent_visits, name='recent_visits'),
    path('doctor/', views.doctor_search, name='doctor_search'),
    path('doctor/visits/<int:visit_id>/', views.visit_detail, name='visit_detail'),
    path('photos/<uuid:photo_id>/', views.private_photo, name='private_photo'),
    path('photos/<uuid:photo_id>/thumbnail/', views.private_photo, {'thumbnail': True}, name='private_thumbnail'),
]
