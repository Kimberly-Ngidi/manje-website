from django.urls import path, include
from . import views

app_name = 'manje'

urlpatterns = [
    path('', views.series_list, name='series_list'),
    path('about/', views.about, name='about'),
    path('reader/', views.reader_home, name='reader'),
    path('series/<slug:slug>/', views.series_detail, name='series_detail'),
    path('series/<slug:slug>/follow/', views.follow_toggle, name='follow_toggle'),
    path('series/<slug:slug>/rate/', views.rate_series, name='rate_series'),
    path('series/<slug:slug>/react/', views.react_series, name='react_series'),
    path('series/<slug:slug>/comment/', views.comment_series, name='comment_series'),
    path('series/<slug:series_slug>/chapter/<int:chapter_number>/', views.chapter_reader, name='chapter_reader'),
    path('series/<slug:series_slug>/chapter/<int:chapter_number>/delete/', views.delete_chapter, name='chapter_delete'),
    path('series/<slug:series_slug>/chapter/<int:chapter_number>/restore/', views.restore_chapter, name='chapter_restore'),
    path('bootstrap-sample/', views.create_sample, name='create_sample'),
    # Registration flows: separate URLs for reader and creator sign-up
    path('register/', views.register, name='register'),
    path('register/reader/', views.register_reader, name='register_reader'),
    path('register/creator/', views.register_creator, name='register_creator'),

    # Override login to handle creator redirects
    path('accounts/login/', views.CustomLoginView.as_view(), name='login'),

    # Creator routes: wrapped server-side with checks in views; UI will show
    # creator links only to creators (via template tag). We keep URLs simple.
    path('creator/', views.creator_dashboard, name='creator_dashboard'),
    path('creator/series/add/', views.create_series, name='create_series'),
    path('creator/series/<int:series_pk>/chapter/add/', views.create_chapter, name='create_chapter'),
    path('creator/profile/edit/', views.edit_profile, name='edit_profile'),
    path('creator/series/<int:series_pk>/edit/', views.edit_series, name='edit_series'),
    path('creator/series/<int:series_pk>/toggle-publish/', views.toggle_publish, name='toggle_publish'),
    path('creator/series/<slug:slug>/preview/', views.preview_series, name='preview_series'),
    path('contact/', views.contact, name='contact'),
]
