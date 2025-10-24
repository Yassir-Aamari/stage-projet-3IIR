from django.urls import path
from django.views.generic import TemplateView
from . import views
from django.contrib.auth.views import LogoutView
from django.views.generic.base import RedirectView
from .views import notifications_api, category_crud_api, souscategorie_crud_api, location_crud_api, export_inventory_data

urlpatterns = [
    # Root path redirect to login
    path('', RedirectView.as_view(url='/login/', permanent=False), name='root_redirect'),

    # Authentication
    path('login/', views.login_view, name='login'),
    path('logout/', LogoutView.as_view(next_page='login'), name='logout'),

    path('sign_up/', views.register_view, name='register'),

    # User pages (simple paths)
    path('useradmin/', views.useradmin_page, name='useradmin_page'),
    path('gestionnaire/<int:user_id>/', views.gestionnaire_page, name='gestionnaire_page'),
    path('employee/<int:user_id>/', views.employee_page, name='employee_page'),

    # Dashboard summaries
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('employee-dashboard/', views.employee_dashboard_view, name='employee_dashboard'),
    path('manager-dashboard/', views.manager_dashboard_view, name='manager_dashboard'),

    # Equipment management
    path('equipment/', views.equipment_list_view, name='equipment_list'),
    path('equipment/create/', views.equipment_create_view, name='equipment_create'),
    path('equipment/<int:pk>/update/', views.equipment_update_view, name='equipment_update'),
    path('equipment/<int:pk>/delete/', views.equipment_delete_view, name='equipment_delete'),
    path('equipment/<int:pk>/movement/', views.stock_movement_view, name='stock_movement'),
    path('equipment/<int:pk>/request/', views.equipment_request_view, name='equipment_request'),
    path('equipment/<int:pk>/history/', views.movements_history_view, name='movements_history'),

    # Requests management
    path('requests/', views.requests_list_view, name='requests_list'),
    path('requests/<int:pk>/approve/', views.approve_request_view, name='approve_request'),
    path('requests/<int:pk>/deny/', views.deny_request_view, name='deny_request'),

    # Categories and locations management
    path('categories/', views.categories_view, name='categories'),
    path('locations/', views.locations_view, name='locations'),

    # User management
    path('users/', views.users_view, name='users'),
    path('users/<int:pk>/update/', views.user_update_view, name='user_update'),
    path('users/<int:pk>/delete/', views.user_delete_view, name='user_delete'),

    # Reports
    path('reports/', views.reports_view, name='reports'),

    # Profile
    path('profile/', views.profile_view, name='profile'),

    # Admin actions (changed from admin_ prefix to useradmin_)
    path('users/add/', views.admin_add_user, name='admin_add_user'),
    path('users/<int:pk>/edit/', views.admin_edit_user, name='admin_edit_user'),
    path('users/<int:pk>/delete/', views.admin_delete_user, name='admin_delete_user'),

    # Export all data
    path('export-all-data/', export_inventory_data, name='export_inventory_data'),

    # API endpoints
    path('api/equipment/', views.equipment_crud_api, name='equipment_crud_api'),
    path('api/notifications/', notifications_api, name='notifications_api'),
    path('api/category/', category_crud_api, name='category_crud_api'),
    path('api/souscategorie/', views.souscategorie_crud_api, name='souscategorie_crud_api'),
    path('api/location/', location_crud_api, name='location_crud_api'),
    path('api/equipment-request/', views.equipment_request_api, name='equipment_request_api'),
    path('equipment-request/<int:pk>/approve/', views.approve_equipment_request, name='approve_equipment_request'),
    path('equipment-request/<int:pk>/reject/', views.reject_equipment_request, name='reject_equipment_request'),

    # Manager (Gestionnaire) specific URLs
    path('gestionnaire/', views.gestionnaire_page_current, name='gestionnaire_page_current'),
    path('manager/equipment/add/', views.manager_add_equipment, name='manager_add_equipment'),
    path('manager/category/add/', views.manager_add_category, name='manager_add_category'),
    path('manager/location/add/', views.manager_add_location, name='manager_add_location'),
    path('manager/category/<int:pk>/edit/', views.manager_edit_category, name='manager_edit_category'),
    path('manager/category/<int:pk>/delete/', views.manager_delete_category, name='manager_delete_category'),
    path('manager/equipment/<int:pk>/edit/', views.manager_edit_equipment, name='manager_edit_equipment'),
    path('manager/equipment/<int:pk>/delete/', views.manager_delete_equipment, name='manager_delete_equipment'),

    # database view URL pattern
    path('database/', views.database_view, name='database'),

    # Employee equipment request form submission
    path('employee/request/', views.employee_request_equipment, name='employee_request_equipment'),

    # Database export and import
    path('database/export/', views.database_export, name='database_export'),
    path('database/import/', views.database_import, name='database_import'),
]
