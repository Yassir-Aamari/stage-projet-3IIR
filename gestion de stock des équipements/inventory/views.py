from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from django.http import JsonResponse, HttpResponseForbidden, HttpResponse, HttpResponseRedirect
from django.db.models import Q, Count, Sum
from django.utils import timezone
from django.core.paginator import Paginator
from django.views.decorators.http import require_POST
from django.contrib.auth.models import User
from django.contrib.auth.forms import AuthenticationForm
from functools import wraps
import uuid
from django.conf import settings

def preserve_session_page(view_func):
    """
    Decorator to preserve session and page state for protected views
    """
    @wraps(view_func)
    @login_required
    def wrapped(request, *args, **kwargs):
        tab_id = request.GET.get('tab_id') or request.POST.get('tab_id') or request.META.get('HTTP_X_TAB_ID')
        
        # If no tab_id is present, check if we have a stored page for any tab
        if not tab_id and request.user.is_authenticated:
            stored_pages = {k: v for k, v in request.session.items() if k.startswith('last_page_')}
            if stored_pages:
                # Find the most recent tab's page
                last_tab = sorted(stored_pages.items(), key=lambda x: x[1])[0][0].replace('last_page_', '')
                return redirect(f"{request.path}?tab_id={last_tab}")
        
        # Store current page in session for this tab if authenticated
        if tab_id and request.user.is_authenticated:
            request.session[f'last_page_{tab_id}'] = request.path
            
        return view_func(request, *args, **kwargs)
    
    return wrapped
from .models import Category, Location, StockItem, EquipmentRequest, StockMovement, UserProfile, Notification, SousCategorie, PendingUser, UsersPending
from .forms import (
    UserRegistrationForm, CategoryForm, LocationForm, StockItemForm,
    StockMovementForm, EquipmentRequestForm, UserProfileForm, UserForm, SearchForm
)
from django.views.decorators.csrf import csrf_exempt
import json
from django.contrib.auth.hashers import make_password
import io
import pandas as pd

from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required

@require_POST
@login_required
def employee_request_equipment(request):
    from .models import EquipmentRequest, Notification, StockItem
    item_id = request.POST.get('item_id')
    quantity = int(request.POST.get('quantity', 1))
    if item_id:
        try:
            item = StockItem.objects.get(id=item_id)
            request_obj = EquipmentRequest.objects.create(
                user=request.user,
                equipment=item,
                quantity=quantity,
                status='pending'
            )
            Notification.objects.create(
                user=request.user,
                role=request.user.userprofile.role,
                action='request',
                equipment=item,
                extra_info=f"{request.user.username} a demandé {item.name}"
            )
        except StockItem.DoesNotExist:
            pass
    return redirect('employee_page_current')

from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required

@require_POST
@login_required
def employee_request_equipment(request):
    from .models import EquipmentRequest, Notification, StockItem
    item_id = request.POST.get('item_id')
    quantity = int(request.POST.get('quantity', 1))
    if item_id:
        try:
            item = StockItem.objects.get(id=item_id)
            request_obj = EquipmentRequest.objects.create(
                user=request.user,
                equipment=item,
                quantity=quantity,
                status='pending'
            )
            Notification.objects.create(
                user=request.user,
                role=request.user.userprofile.role,
                action='request',
                equipment=item,
                extra_info=f"{request.user.username} a demandé {item.name}"
            )
        except StockItem.DoesNotExist:
            pass
    return redirect('employee_page_current')


def is_admin(user):
    """Vérifie si l'utilisateur est admin"""
    try:
        return user.userprofile.role == 'Admin'
    except UserProfile.DoesNotExist:
        return False


def is_manager(user):
    """Vérifie si l'utilisateur est gestionnaire ou admin"""
    try:
        return user.userprofile.role in ['Gestionnaire', 'Admin']
    except UserProfile.DoesNotExist:
        return False


def is_admin_or_manager(user):
    """Return True if user is Admin or Gestionnaire."""
    try:
        return user.userprofile.role in ['Admin', 'Gestionnaire']
    except UserProfile.DoesNotExist:
        return False


def get_user_role(user):
    """Récupère le rôle de l'utilisateur"""
    try:
        return user.userprofile.role
    except UserProfile.DoesNotExist:
        return 'Employé'


@preserve_session_page
def employee_page_current(request):
    """Redirect to personalized employee page"""
    return redirect('employee_page', user_id=request.user.id)

@preserve_session_page
def employee_page(request, user_id):
    """Employee page view"""
    user = request.user
    context = {
        'user': user,
        'role': user.userprofile.role,
        'equipments': StockItem.objects.all().select_related('category', 'location').order_by('name'),
        'equipment_requests': EquipmentRequest.objects.filter(
            user=user
        ).select_related('equipment').order_by('-created_at'),
    }
    return render(request, 'employee.html', context)

@preserve_session_page
def gestionnaire_page_current(request):
    """Redirect to personalized manager page"""
    if not is_manager(request.user):
        messages.error(request, "Accès non autorisé")
        return redirect('login')
    return redirect('gestionnaire_page', user_id=request.user.id)

@preserve_session_page
def gestionnaire_page(request, user_id):
    """Page gestionnaire view"""
    if not is_manager(request.user):
        messages.error(request, "Accès non autorisé")
        return redirect('login')
    
    user = get_object_or_404(User, id=user_id)
    # Use the same context as admin, except users/pending_users
    categories = Category.objects.all()
    locations = Location.objects.all()
    souscategories = SousCategorie.objects.all().select_related('categorie')
    equipments = StockItem.objects.all().select_related('category', 'location')
    en_stock_count = StockItem.objects.filter(status='En stock').count()
    stock_bas_count = StockItem.objects.filter(status='Stock bas').count()
    rupture_count = StockItem.objects.filter(status='En rupture de stock').count()
    equipment_requests = EquipmentRequest.objects.filter(user__userprofile__role='Employé').select_related('user', 'equipment')

    context = {
        'user': user,
        'role': 'Gestionnaire',
        'categories': categories,
        'locations': locations,
        'souscategories': souscategories,
        'equipments': equipments,
        'en_stock_count': en_stock_count,
        'stock_bas_count': stock_bas_count,
        'rupture_count': rupture_count,
        'equipment_requests': equipment_requests,
        # Do NOT include 'users' or 'pending_users'
    }
    return render(request, 'gestionnaire.html', context)

import pandas as pd
from django.http import HttpResponse
from django.apps import apps
import io

@preserve_session_page
@user_passes_test(is_admin_or_manager)
def database_view(request):
    user_role = get_user_role(request.user)
    categories = Category.objects.all()
    souscategories = SousCategorie.objects.all()
    locations = Location.objects.all()
    equipments = StockItem.objects.all()
    equipment_requests = EquipmentRequest.objects.all()
    stock_movements = StockMovement.objects.all()
    user_profiles = UserProfile.objects.all()

    users = User.objects.all().select_related('userprofile') if user_role == 'Admin' else None

    return_to = request.GET.get('return_to', None)
    # Use return_to to override user_role for button logic
    if return_to == 'admin':
        user_role = 'Admin'
    elif return_to == 'gestionnaire':
        user_role = 'Gestionnaire'
    else:
        user_role = get_user_role(request.user)

    if request.method == 'POST':
        import_type = request.POST.get('import_type')
        export_type = request.POST.get('export_type')

        if import_type:
            import_file = request.FILES.get('import_file')
            if import_file:
                try:
                    import pandas as pd
                    df = pd.read_excel(import_file)
                    if import_type == 'users':
                        # Import users
                        for _, row in df.iterrows():
                            user, created = User.objects.get_or_create(
                                username=row.get('username'),
                                defaults={
                                    'email': row.get('email'),
                                    'first_name': row.get('first_name'),
                                    'last_name': row.get('last_name'),
                                }
                            )
                            if created:
                                user.set_password('defaultpassword')  # Set a default password or handle securely
                                user.save()
                    elif import_type == 'all':
                        # Import all data from Excel sheets
                        try:
                            # Categories
                            if 'Catégories' in df.sheet_names:
                                categories_df = pd.read_excel(import_file, sheet_name='Catégories')
                                for _, row in categories_df.iterrows():
                                    Category.objects.get_or_create(name=row['Nom'])

                            # Sous-catégories
                            if 'Sous-catégories' in df.sheet_names:
                                souscat_df = pd.read_excel(import_file, sheet_name='Sous-catégories')
                                for _, row in souscat_df.iterrows():
                                    cat, _ = Category.objects.get_or_create(name=row['Catégorie'])
                                    SousCategorie.objects.get_or_create(nom=row['Nom'], categorie=cat)

                            # Localisations
                            if 'Localisations' in df.sheet_names:
                                loc_df = pd.read_excel(import_file, sheet_name='Localisations')
                                for _, row in loc_df.iterrows():
                                    Location.objects.get_or_create(name=row['Nom'], city=row['Ville'])

                            # Equipements
                            if 'Equipements' in df.sheet_names:
                                equip_df = pd.read_excel(import_file, sheet_name='Equipements')
                                for _, row in equip_df.iterrows():
                                    cat, _ = Category.objects.get_or_create(name=row['Catégorie'])
                                    loc, _ = Location.objects.get_or_create(name=row['Localisation'].split(',')[0].strip())
                                    StockItem.objects.get_or_create(
                                        name=row['Nom'],
                                        category=cat,
                                        sous_categorie_nom=row.get('Sous-catégorie', ''),
                                        quantity=row.get('Quantité', 0),
                                        status=row.get('Statut', ''),
                                        location=loc
                                    )

                            # Utilisateurs
                            if 'Utilisateurs' in df.sheet_names:
                                users_df = pd.read_excel(import_file, sheet_name='Utilisateurs')
                                for _, row in users_df.iterrows():
                                    user, created = User.objects.get_or_create(
                                        username=row['username'],
                                        defaults={
                                            'email': row.get('email', ''),
                                            'first_name': row.get('first_name', ''),
                                            'last_name': row.get('last_name', ''),
                                        }
                                    )
                                    if created:
                                        user.set_password('defaultpassword')
                                        user.save()

                            # Profils utilisateurs
                            if 'Profils utilisateurs' in df.sheet_names:
                                profiles_df = pd.read_excel(import_file, sheet_name='Profils utilisateurs')
                                for _, row in profiles_df.iterrows():
                                    try:
                                        user = User.objects.get(username=row['Utilisateur'])
                                        UserProfile.objects.get_or_create(user=user, role=row['Rôle'])
                                    except User.DoesNotExist:
                                        continue

                            # Demandes
                            if 'Demandes' in df.sheet_names:
                                requests_df = pd.read_excel(import_file, sheet_name='Demandes')
                                for _, row in requests_df.iterrows():
                                    try:
                                        user = User.objects.get(username=row['Utilisateur'])
                                        equipment = StockItem.objects.get(name=row['Équipement'])
                                        EquipmentRequest.objects.get_or_create(
                                            user=user,
                                            equipment=equipment,
                                            quantity=row.get('Quantité', 0),
                                            status=row.get('Statut', ''),
                                            created_at=row.get('Date')
                                        )
                                    except (User.DoesNotExist, StockItem.DoesNotExist):
                                        continue

                            messages.success(request, 'Importation réussie.')
                        except Exception as e:
                            messages.error(request, f'Erreur lors de l\'importation: {e}')
                    messages.success(request, 'Importation réussie.')
                except Exception as e:
                    messages.error(request, f'Erreur lors de l\'importation: {e}')
            else:
                messages.error(request, 'Aucun fichier importé.')

        if export_type == 'users':
            return export_users_data(request)

        if export_type == 'all':
            # Export all data except StockMovement
            return export_inventory_data(request)

    context = {
        'user_role': user_role,
        'users': users,
        'user_profiles': user_profiles,
        'categories': categories,
        'souscategories': souscategories,
        'locations': locations,
        'equipments': equipments,
        'equipment_requests': equipment_requests,
        'stock_movements': stock_movements,
        'return_to': return_to,
    }
    return render(request, 'database.html', context)


from .export_utils import export_users_data, export_inventory_data

from .decorators import preserve_session_page

@preserve_session_page
def useradmin_page_current(request):
    """Redirect to personalized admin page"""
    if not is_admin(request.user):
        return redirect('login')
    return redirect('useradmin_page')

@preserve_session_page
def useradmin_page(request):
    """Admin page view"""
    if not is_admin(request.user):
        messages.error(request, "Accès non autorisé")
        return redirect('login')
    
    # Get all required data
    users = User.objects.all().select_related('userprofile')
    categories = Category.objects.all()
    locations = Location.objects.all()
    souscategories = SousCategorie.objects.all().select_related('categorie')
    equipments = StockItem.objects.all().select_related('category', 'location')
    
    # Get counts for dashboard stats
    en_stock_count = StockItem.objects.filter(status='En stock').count()
    stock_bas_count = StockItem.objects.filter(status='Stock bas').count()
    rupture_count = StockItem.objects.filter(status='En rupture de stock').count()
    
    pending_users = UsersPending.objects.all().order_by('-date_submitted')
    
    context = {
        'user': request.user,
        'role': 'Admin',
        'users': users,
        'categories': categories,
        'locations': locations,
        'souscategories': souscategories,
        'equipments': equipments,
        'en_stock_count': en_stock_count,
        'stock_bas_count': stock_bas_count,
        'rupture_count': rupture_count,
        'pending_users': pending_users,
    }
    
    return render(request, 'admin.html', context)


from django.shortcuts import redirect

from django.shortcuts import redirect

from django.shortcuts import redirect

def login_view(request):
    """Vue de connexion"""
    next_url = request.GET.get('next') or request.POST.get('next')
    
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                tab_id = f"tab-{uuid.uuid4().hex[:16]}"
                request.session['tab_id'] = tab_id
                # Determine redirect URL
                if next_url:
                    if 'tab_id=' not in next_url:
                        if '?' in next_url:
                            next_url += f'&tab_id={tab_id}'
                        else:
                            next_url += f'?tab_id={tab_id}'
                    redirect_url = next_url
                else:
                    role = get_user_role(user)
                    if role == 'Admin':
                        redirect_url = f'/useradmin/?tab_id={tab_id}'
                    elif role == 'Gestionnaire':
                        redirect_url = f'/gestionnaire/{user.id}/?tab_id={tab_id}'
                    else:
                        redirect_url = f'/employee/{user.id}/?tab_id={tab_id}'
                # Set the tab-specific session cookie in the response
                response = HttpResponseRedirect(redirect_url)
                cookie_name = f"{settings.SESSION_COOKIE_NAME}_{tab_id}"
                session_key = request.session.session_key
                response.set_cookie(
                    cookie_name,
                    session_key,
                    max_age=settings.SESSION_COOKIE_AGE,
                    path=settings.SESSION_COOKIE_PATH,
                    domain=settings.SESSION_COOKIE_DOMAIN,
                    secure=settings.SESSION_COOKIE_SECURE,
                    httponly=settings.SESSION_COOKIE_HTTPONLY,
                    samesite=settings.SESSION_COOKIE_SAMESITE,
                )
                # Also set the default sessionid cookie for Django auth
                response.set_cookie(
                    settings.SESSION_COOKIE_NAME,
                    session_key,
                    max_age=settings.SESSION_COOKIE_AGE,
                    path=settings.SESSION_COOKIE_PATH,
                    domain=settings.SESSION_COOKIE_DOMAIN,
                    secure=settings.SESSION_COOKIE_SECURE,
                    httponly=settings.SESSION_COOKIE_HTTPONLY,
                    samesite=settings.SESSION_COOKIE_SAMESITE,
                )
                return response
            else:
                messages.error(request, 'Nom d\'utilisateur ou mot de passe incorrect.')
        else:
            messages.error(request, 'Nom d\'utilisateur ou mot de passe incorrect.')
    else:
        if request.user.is_authenticated:
            if next_url:
                return redirect(next_url)
            logout(request)
        form = AuthenticationForm()
    
    return render(request, 'login.html', {
        'form': form,
        'next': next_url
    })


@csrf_exempt
def register_view(request):
    """Vue d'inscription"""
    if request.user.is_authenticated:
        return redirect('login')
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            UsersPending.objects.create(
                username=data['username'],
                last_name=data['last_name'],
                first_name=data['first_name'],
                email=data['email'],
                password=make_password(data['password1']),
                role='Employé'
            )
            # Always redirect to pending_approval after saving
            return render(request, 'pending_approval.html')
    else:
        form = UserRegistrationForm()
    return render(request, 'sign_up.html', {'form': form})


from django.contrib.auth.decorators import login_required

@login_required
def dashboard_view(request):
    """Dashboard view showing overview statistics"""
    context = {
        'en_stock_count': StockItem.objects.filter(status='En stock').count(),
        'stock_bas_count': StockItem.objects.filter(status='Stock bas').count(),
        'rupture_count': StockItem.objects.filter(status='En rupture de stock').count(),
        'recent_activities': StockMovement.objects.all().order_by('-date')[:5]
    }
    return render(request, 'dashboard.html', context)


@login_required
def employee_dashboard_view(request):
    """Vue du tableau de bord employé"""
    user_role = get_user_role(request.user)
    
    # Vérifier que l'utilisateur est un employé
    if user_role not in ['Employé']:
        messages.error(request, 'Accès non autorisé.')
        return redirect('dashboard')
    
    # Statistiques spécifiques à l'employé
    my_requests_count = EquipmentRequest.objects.filter(user=request.user).count()
    approved_requests_count = EquipmentRequest.objects.filter(user=request.user, status='Approuvée').count()
    pending_requests_count = EquipmentRequest.objects.filter(user=request.user, status='En attente').count()
    available_items_count = StockItem.objects.filter(quantity__gt=0).count()
    
    # Demandes récentes de l'employé
    my_recent_requests = EquipmentRequest.objects.filter(user=request.user).order_by('-date')[:5]
    
    # Équipements disponibles
    available_items = StockItem.objects.filter(quantity__gt=0).order_by('-quantity')[:10]
    
    context = {
        'user_role': user_role,
        'my_requests_count': my_requests_count,
        'approved_requests_count': approved_requests_count,
        'pending_requests_count': pending_requests_count,
        'available_items_count': available_items_count,
        'my_recent_requests': my_recent_requests,
        'available_items': available_items,
    }
    
    return render(request, 'inventory/employee_dashboard.html', context)


@login_required
def manager_dashboard_view(request):
    """Vue du tableau de bord gestionnaire"""
    user_role = get_user_role(request.user)
    
    # Vérifier que l'utilisateur est un gestionnaire ou admin
    if user_role not in ['Gestionnaire', 'Admin']:
        messages.error(request, 'Accès non autorisé.')
        return redirect('dashboard')
    
    # Statistiques spécifiques au gestionnaire
    pending_requests_count = EquipmentRequest.objects.filter(status='En attente').count()
    low_stock_count = StockItem.objects.filter(quantity__lt=10, quantity__gt=0).count()
    today_movements_count = StockMovement.objects.filter(date__date=timezone.now().date()).count()
    total_value = StockItem.objects.aggregate(total=Sum('price'))['total'] or 0
    
    # Demandes en attente
    pending_requests = EquipmentRequest.objects.filter(status='En attente').order_by('date')[:10]
    
    # Équipements en stock bas
    low_stock_items = StockItem.objects.filter(quantity__lt=10, quantity__gt=0).order_by('quantity')[:10]
    
    # Mouvements récents
    recent_movements = StockMovement.objects.all().order_by('-date')[:10]
    
    context = {
        'user_role': user_role,
        'pending_requests_count': pending_requests_count,
        'low_stock_count': low_stock_count,
        'today_movements_count': today_movements_count,
        'total_value': total_value,
        'pending_requests': pending_requests,
        'low_stock_items': low_stock_items,
        'recent_movements': recent_movements,
    }
    
    return render(request, 'inventory/manager_dashboard.html', context)


@login_required
def equipment_list_view(request):
    """Vue de la liste des équipements"""
    search_form = SearchForm(request.GET)
    items = StockItem.objects.all()
    
    # Filtrage
    if search_form.is_valid():
        search = search_form.cleaned_data.get('search')
        category = search_form.cleaned_data.get('category')
        location = search_form.cleaned_data.get('location')
        
        if search:
            items = items.filter(
                Q(name__icontains=search) |
                Q(category__name__icontains=search) |
                Q(location__name__icontains=search)
            )
        
        if category:
            items = items.filter(category=category)
        
        if location:
            items = items.filter(location=location)
    
    # Pagination
    paginator = Paginator(items, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_form': search_form,
        'user_role': get_user_role(request.user),
    }
    
    return render(request, 'inventory/equipment_list.html', context)


@login_required
@user_passes_test(is_manager)
def equipment_create_view(request):
    """Vue de création d'équipement"""
    if request.method == 'POST':
        form = StockItemForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Équipement créé avec succès!')
            return redirect('equipment_list')
    else:
        form = StockItemForm()
    
    return render(request, 'inventory/equipment_form.html', {
        'form': form,
        'title': 'Ajouter un équipement'
    })


@login_required
@user_passes_test(is_manager)
def equipment_update_view(request, pk):
    """Vue de modification d'équipement"""
    item = get_object_or_404(StockItem, pk=pk)
    
    if request.method == 'POST':
        form = StockItemForm(request.POST, instance=item)
        if form.is_valid():
            form.save()
            messages.success(request, 'Équipement modifié avec succès!')
            return redirect('equipment_list')
    else:
        form = StockItemForm(instance=item)
    
    return render(request, 'inventory/equipment_form.html', {
        'form': form,
        'item': item,
        'title': 'Modifier l\'équipement'
    })


@login_required
@user_passes_test(is_manager)
def equipment_delete_view(request, pk):
    """Vue de suppression d'équipement"""
    item = get_object_or_404(StockItem, pk=pk)
    
    if request.method == 'POST':
        item.delete()
        messages.success(request, 'Équipement supprimé avec succès!')
        return redirect('equipment_list')
    
    return render(request, 'inventory/equipment_confirm_delete.html', {
        'item': item
    })


@login_required
@user_passes_test(is_manager)
def stock_movement_view(request, pk):
    """Vue de mouvement de stock"""
    item = get_object_or_404(StockItem, pk=pk)
    
    if request.method == 'POST':
        form = StockMovementForm(request.POST)
        if form.is_valid():
            movement = form.save(commit=False)
            movement.item = item
            movement.user = request.user
            
            # Vérifier la quantité disponible pour les sorties
            if movement.movement_type == 'out' and movement.quantity > item.quantity:
                messages.error(request, 'Quantité insuffisante en stock!')
                return render(request, 'inventory/stock_movement.html', {
                    'form': form,
                    'item': item
                })
            
            # Mettre à jour la quantité
            if movement.movement_type == 'in':
                item.quantity += movement.quantity
            else:
                item.quantity -= movement.quantity
            
            item.save()
            movement.save()
            
            messages.success(request, f'Mouvement de stock enregistré: {movement.get_movement_type_display()} de {movement.quantity} unités.')
            return redirect('equipment_list')
    else:
        form = StockMovementForm()
    
    return render(request, 'inventory/stock_movement.html', {
        'form': form,
        'item': item
    })


@login_required
def equipment_request_view(request, pk):
    """Vue de demande d'équipement"""
    item = get_object_or_404(StockItem, pk=pk)
    
    if request.method == 'POST':
        form = EquipmentRequestForm(request.POST)
        if form.is_valid():
            request_obj = form.save(commit=False)
            request_obj.user = request.user
            request_obj.equipment = item
            request_obj.save()
            
            messages.success(request, f'Demande pour {item.name} envoyée avec succès!')
            return redirect('equipment_list')
    else:
        form = EquipmentRequestForm(initial={'item': item})
    
    return render(request, 'inventory/equipment_request.html', {
        'form': form,
        'item': item
    })


@login_required
@user_passes_test(is_manager)
def requests_list_view(request):
    """Vue de la liste des demandes"""
    requests = EquipmentRequest.objects.filter(user__userprofile__role='Employé').order_by('-created_at')
    
    # Filtrage par statut
    status_filter = request.GET.get('status')
    if status_filter:
        requests = requests.filter(status=status_filter)
    
    # Pagination
    paginator = Paginator(requests, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'inventory/requests_list.html', {
        'page_obj': page_obj,
        'status_filter': status_filter
    })


@login_required
@user_passes_test(is_manager)
@require_POST
def approve_request_view(request, pk):
    """Vue d'approbation de demande"""
    request_obj = get_object_or_404(EquipmentRequest, pk=pk)
    tab_id = request.POST.get('tab_id') or request.GET.get('tab_id') or request.META.get('HTTP_X_TAB_ID')
    if request_obj.status == 'En attente':
        request_obj.status = 'Approuvée'
        request_obj.save()
        StockMovement.objects.create(
            item=request_obj.item,
            user=request.user,
            movement_type='out',
            quantity=1,
            notes=f'Demande approuvée pour {request_obj.user.get_full_name()}'
        )
        messages.success(request, 'Demande approuvée avec succès!')
    # Always redirect with tab_id
    if tab_id:
        return redirect(f'/gestionnaire_page_current/?tab_id={tab_id}')
    return redirect('requests_list')


@login_required
@user_passes_test(is_manager)
@require_POST
def deny_request_view(request, pk):
    """Vue de refus de demande"""
    request_obj = get_object_or_404(EquipmentRequest, pk=pk)
    tab_id = request.POST.get('tab_id') or request.GET.get('tab_id') or request.META.get('HTTP_X_TAB_ID')
    if request_obj.status == 'En attente':
        request_obj.status = 'Refusée'
        request_obj.save()
        messages.success(request, 'Demande refusée.')
    # Always redirect with tab_id
    if tab_id:
        return redirect(f'/gestionnaire_page_current/?tab_id={tab_id}')
    return redirect('requests_list')


@login_required
@user_passes_test(is_manager)
def categories_view(request):
    """Vue de gestion des catégories"""
    categories = Category.objects.all()
    
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Catégorie créée avec succès!')
            return redirect('categories')
    else:
        form = CategoryForm()
    
    return render(request, 'inventory/categories.html', {
        'categories': categories,
        'form': form
    })


@login_required
@user_passes_test(is_manager)
def locations_view(request):
    """Vue de gestion des localisations"""
    locations = Location.objects.all()
    
    if request.method == 'POST':
        form = LocationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Localisation créée avec succès!')
            return redirect('locations')
    else:
        form = LocationForm()
    
    return render(request, 'inventory/locations.html', {
        'locations': locations,
        'form': form
    })


@login_required
@user_passes_test(is_admin)
def users_view(request):
    """Vue de gestion des utilisateurs"""
    users = User.objects.all().select_related('userprofile')
    
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Utilisateur créé avec succès!')
            return redirect('users')
    else:
        form = UserRegistrationForm()
    
    return render(request, 'inventory/users.html', {
        'users': users,
        'form': form
    })


@login_required
@user_passes_test(is_admin)
def user_update_view(request, pk):
    """Vue de modification d'utilisateur"""
    user = get_object_or_404(User, pk=pk)
    
    if request.method == 'POST':
        user_form = UserForm(request.POST, instance=user)
        profile_form = UserProfileForm(request.POST, request.FILES, instance=user.userprofile)
        
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Utilisateur modifié avec succès!')
            return redirect('users')
    else:
        user_form = UserForm(instance=user)
        profile_form = UserProfileForm(instance=user.userprofile)
    
    return render(request, 'inventory/user_form.html', {
        'user_form': user_form,
        'profile_form': profile_form,
        'user_obj': user
    })


@login_required
@user_passes_test(is_admin)
def user_delete_view(request, pk):
    """Vue de suppression d'utilisateur"""
    user = get_object_or_404(User, pk=pk)
    
    if request.method == 'POST':
        user.delete()
        messages.success(request, 'Utilisateur supprimé avec succès!')
        return redirect('useradmin_page')
    
    return render(request, 'inventory/user_confirm_delete.html', {
        'user_obj': user
    })


@login_required
def reports_view(request):
    """Vue des rapports"""
    if not is_manager(request.user):
        return HttpResponseForbidden("Accès non autorisé")
    
    # Données pour les graphiques
    stock_data = []
    for item in StockItem.objects.all():
        stock_data.append({
            'name': item.name,
            'quantity': item.quantity,
            'status': item.status
        })
    
    # Statistiques par catégorie
    category_stats = Category.objects.annotate(
        item_count=Count('stockitem'),
        total_quantity=Sum('stockitem__quantity')
    )
    
    # Statistiques par localisation
    location_stats = Location.objects.annotate(
        item_count=Count('stockitem'),
        total_quantity=Sum('stockitem__quantity')
    )
    
    context = {
        'stock_data': stock_data,
        'category_stats': category_stats,
        'location_stats': location_stats,
    }
    
    return render(request, 'inventory/reports.html', context)


@login_required
def profile_view(request):
    """Vue du profil utilisateur"""
    if request.method == 'POST':
        user_form = UserForm(request.POST, instance=request.user)
        profile_form = UserProfileForm(request.POST, request.FILES, instance=request.user.userprofile)
        
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Profil mis à jour avec succès!')
            return redirect('profile')
    else:
        user_form = UserForm(instance=request.user)
        profile_form = UserProfileForm(instance=request.user.userprofile)
    
    return render(request, 'inventory/profile.html', {
        'user_form': user_form,
        'profile_form': profile_form
    })


@login_required
def movements_history_view(request, pk):
    """Vue de l'historique des mouvements"""
    item = get_object_or_404(StockItem, pk=pk)
    movements = StockMovement.objects.filter(item=item).order_by('-date')
    
    return render(request, 'inventory/movements_history.html', {
        'item': item,
        'movements': movements
    })


def admin_page(request):
    context = {
        'equipments': StockItem.objects.select_related('category', 'location').all(),
        # ...rest of context...
    }
    return render(request, 'admin.html', context)


from django.shortcuts import render
from .models import Category, Location, StockItem

def category_list(request):
    categories = Category.objects.all()
    return render(request, 'inventory/category_list.html', {'categories': categories})

def location_list(request):
    locations = Location.objects.all()
    return render(request, 'inventory/location_list.html', {'locations': locations})

def stockitem_list(request):
    items = StockItem.objects.all()
    return render(request, 'inventory/stockitem_list.html', {'items': items})


def employee_page(request, user_id):
    """Page employé spécifique (placeholder)"""
    user = get_object_or_404(User, id=user_id)
    context = {
        'user': user,
        'role': user.userprofile.role,
        'equipments': StockItem.objects.filter(quantity__gt=0).select_related('category', 'location').order_by('name'),
        'equipment_requests': EquipmentRequest.objects.filter(
            user=user
        ).select_related('equipment').order_by('-created_at'),
    }
    return render(request, 'employee.html', context)

# --- Admin user management ---
@require_POST
@login_required
def admin_add_user(request):
    tab_id = get_tab_id(request)
    if not is_admin(request.user):
        messages.error(request, "Permission denied")
        # Do NOT call logout here
        if tab_id:
            return redirect(f'/useradmin/?tab_id={tab_id}')
        return redirect('useradmin_page')
    
    try:
        user = User.objects.create_user(
            username=request.POST['username'],
            email=request.POST['email'],
            password=request.POST['password1'],
            first_name=request.POST['first_name'],
            last_name=request.POST['last_name'],
            is_active=True
        )
        UserProfile.objects.create(user=user, role=request.POST['role'])
        messages.success(request, "Utilisateur créé avec succès")
    except Exception as e:
        messages.error(request, str(e))
    
    # After processing, always redirect with tab_id
    if tab_id:
        return redirect(f'/useradmin/?tab_id={tab_id}')
    return redirect('useradmin_page')

@require_POST
@login_required
@user_passes_test(is_admin)
def admin_edit_user(request, pk):
    tab_id = get_tab_id(request)
    if not is_admin(request.user):
        messages.error(request, "Permission denied")
        return redirect('useradmin_page')
    
    try:
        user = User.objects.get(pk=pk)
        user.username = request.POST.get('username', user.username)
        user.email = request.POST.get('email', user.email)
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        
        if request.POST.get('password'):
            user.set_password(request.POST['password'])
        
        user.save()
        
        profile = user.userprofile
        profile.role = request.POST.get('role', profile.role)
        profile.save()
        
        messages.success(request, "Utilisateur modifié avec succès")
    except Exception as e:
        messages.error(request, str(e))
    
    if tab_id:
        return redirect(f'/useradmin/?tab_id={tab_id}')
    return redirect('useradmin_page')

@require_POST
@login_required
@user_passes_test(is_admin)
def admin_delete_user(request, pk):
    tab_id = get_tab_id(request)
    if not is_admin(request.user):
        messages.error(request, "Permission denied")
        return redirect('useradmin_page')
    
    try:
        user = User.objects.get(pk=pk)
        if user == request.user:
            messages.error(request, "Vous ne pouvez pas supprimer votre propre compte")
        else:
            username = user.username
            user.delete()
            messages.success(request, f"Utilisateur {username} supprimé avec succès")
            return redirect('useradmin_page')  # Change this line to redirect to admin page
    except User.DoesNotExist:
        messages.error(request, "Utilisateur non trouvé")
    
    if tab_id:
        return redirect(f'/useradmin/?tab_id={tab_id}')
    return redirect('useradmin_page')

# --- Gestionnaire management ---
@require_POST
@login_required
def manager_add_category(request):
    tab_id = get_tab_id(request)
    # TODO: implement category add logic
    if tab_id:
        return redirect(f'/gestionnaire/{request.user.id}/?tab_id={tab_id}')
    return redirect('gestionnaire_page_current')

@require_POST
@login_required
def manager_add_location(request):
    tab_id = get_tab_id(request)
    # TODO: implement location add logic
    if tab_id:
        return redirect(f'/gestionnaire/{request.user.id}/?tab_id={tab_id}')
    return redirect('gestionnaire_page_current')

@require_POST
@login_required
def manager_add_equipment(request):
    tab_id = get_tab_id(request)
    if not is_manager(request.user):
        messages.error(request, "Permission denied")
        return redirect('gestionnaire_page')
    
    try:
        category = Category.objects.get(id=request.POST.get('category'))
        location = Location.objects.get(id=request.POST.get('location'))
        
        equipment = StockItem.objects.create(
            name=request.POST['name'],
            category=category,
            sous_categorie_nom=request.POST.get('sous_categorie_nom'),
            quantity=int(request.POST['quantity']),
            status=request.POST['status'],
            location=location
        )
        messages.success(request, "Équipement ajouté avec succès")
    except Exception as e:
        messages.error(request, str(e))
    
    if tab_id:
        return redirect(f'/gestionnaire/{request.user.id}/?tab_id={tab_id}')
    return redirect('gestionnaire_page')

@require_POST
@login_required
def manager_edit_category(request, pk):
    tab_id = get_tab_id(request)
    if not is_manager(request.user):
        messages.error(request, "Permission denied")
        return redirect('gestionnaire_page')
    
    try:
        category = Category.objects.get(pk=pk)
        category.name = request.POST.get('name')
        category.save()
        messages.success(request, "Catégorie modifiée avec succès")
    except Exception as e:
        messages.error(request, str(e))
    
    if tab_id:
        return redirect(f'/gestionnaire/{request.user.id}/?tab_id={tab_id}')
    return redirect('gestionnaire_page')

@require_POST
@login_required
def manager_delete_category(request, pk):
    tab_id = get_tab_id(request)
    if not is_manager(request.user):
        messages.error(request, "Permission denied")
        return redirect('gestionnaire_page')
    
    try:
        category = Category.objects.get(pk=pk)
        category.delete()
        messages.success(request, "Catégorie supprimée avec succès")
    except Exception as e:
        messages.error(request, str(e))
    
    if tab_id:
        return redirect(f'/gestionnaire/{request.user.id}/?tab_id={tab_id}')
    return redirect('gestionnaire_page')

@require_POST
@login_required
def manager_edit_equipment(request, pk):
    tab_id = get_tab_id(request)
    if not is_manager(request.user):
        messages.error(request, "Permission denied")
        return redirect('gestionnaire_page')
    
    try:
        equipment = StockItem.objects.get(pk=pk)
        category = Category.objects.get(id=request.POST.get('category'))
        location = Location.objects.get(id=request.POST.get('location'))
        
        equipment.name = request.POST.get('name')
        equipment.category = category
        equipment.sous_categorie_nom = request.POST.get('sous_categorie_nom')
        equipment.quantity = int(request.POST.get('quantity'))
        equipment.status = request.POST.get('status')
        equipment.location = location
        equipment.save()
        
        messages.success(request, "Équipement modifié avec succès")
    except Exception as e:
        messages.error(request, str(e))
    
    if tab_id:
        return redirect(f'/gestionnaire/{request.user.id}/?tab_id={tab_id}')
    return redirect('gestionnaire_page')

@require_POST
@login_required
def manager_delete_equipment(request, pk):
    tab_id = get_tab_id(request)
    if not is_manager(request.user):
        messages.error(request, "Permission denied")
        return redirect('gestionnaire_page')
    
    try:
        equipment = StockItem.objects.get(pk=pk)
        name = equipment.name
        equipment.delete()
        messages.success(request, f"Équipement {name} supprimé avec succès")
    except Exception as e:
        messages.error(request, str(e))
    
    if tab_id:
        return redirect(f'/gestionnaire/{request.user.id}/?tab_id={tab_id}')
    return redirect('gestionnaire_page')

# --- Employé equipment request ---
@require_POST
@login_required
def employee_request_equipment(request):
    tab_id = get_tab_id(request)
    from .models import EquipmentRequest, Notification, StockItem
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"User making equipment request: {request.user} (id: {request.user.id})")
    item_id = request.POST.get('item_id')
    quantity = int(request.POST.get('quantity', 1))
    if item_id:
        try:
            item = StockItem.objects.get(id=item_id)
            request_obj = EquipmentRequest.objects.create(
                user=request.user,
                equipment=item,
                quantity=quantity,
                status='pending'
            )
            Notification.objects.create(
                user=request.user,
                role=request.user.userprofile.role,
                action='request',
                equipment=item,
                extra_info=f"{request.user.first_name} {request.user.last_name} a demandé {item.name}"
            )
        except StockItem.DoesNotExist:
            pass
    if tab_id:
        return redirect(f'/employee/{request.user.id}/?tab_id={tab_id}')
    return redirect('employee_page_current')

@login_required
def notifications_api(request):
    # Get the latest 20 notifications
    from .models import Notification
    notifications = Notification.objects.select_related('user', 'equipment').order_by('-timestamp')[:20]
    data = []
    for n in notifications:
        data.append({
            'user': n.user.get_full_name() or n.user.username,
            'role': n.role,
            'action': n.get_action_display(),
            'equipment': n.equipment.name if n.equipment else '',
            'extra_info': n.extra_info,
            'timestamp': n.timestamp.strftime('%Y-%m-%d %H:%M'),
        })
    return JsonResponse({'notifications': data})

@csrf_exempt
@login_required
@user_passes_test(is_admin_or_manager)
def category_crud_api(request):
    # Handles add, edit, delete for Category
    from django.forms.models import model_to_dict
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add':
            name = request.POST.get('name')
            if not name:
                return JsonResponse({'success': False, 'error': 'Le nom est requis.'})
            cat = Category.objects.create(name=name)
            return JsonResponse({'success': True, 'category': model_to_dict(cat)})
        elif action == 'edit':
            cat_id = request.POST.get('id')
            name = request.POST.get('name')
            try:
                cat = Category.objects.get(id=cat_id)
                cat.name = name
                cat.save()
                return JsonResponse({'success': True, 'category': model_to_dict(cat)})
            except Category.DoesNotExist:
                return JsonResponse({'success': False, 'error': 'Catégorie non trouvée.'})
        elif action == 'delete':
            cat_id = request.POST.get('id')
            try:
                cat = Category.objects.get(id=cat_id)
                cat.delete()
                return JsonResponse({'success': True})
            except Category.DoesNotExist:
                return JsonResponse({'success': False, 'error': 'Catégorie non trouvée.'})
    return JsonResponse({'success': False, 'error': 'Méthode non autorisée.'})

@csrf_exempt
@login_required
@user_passes_test(is_admin_or_manager)
def souscategorie_crud_api(request):
    # Handles add, edit, delete for SousCategorie
    from django.forms.models import model_to_dict
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add':
            nom = request.POST.get('nom')
            categorie_id = request.POST.get('categorie') 
            if not nom or not categorie_id:
                return JsonResponse({'success': False, 'error': 'Nom et catégorie requis.'})
                
            try:
                categorie = Category.objects.get(id=categorie_id)
                souscategorie = SousCategorie.objects.create(
                    nom=nom,
                    categorie=categorie
                )
                
                return JsonResponse({
                    'success': True,
                    'souscategorie': {
                        'id': souscategorie.id,
                        'nom': souscategorie.nom,
                        'categorie': souscategorie.categorie.id,
                        'categorie_name': souscategorie.categorie.name
                    }
                })
            except Exception as e:
                return JsonResponse({'success': False, 'error': str(e)})
        elif action == 'edit':
            sub_id = request.POST.get('id')
            nom = request.POST.get('nom')  # Changed from 'name' to 'nom'
            categorie_id = request.POST.get('categorie')
            try:
                sub = SousCategorie.objects.get(id=sub_id)
                cat = Category.objects.get(id=categorie_id)
                sub.nom = nom  # Make sure this matches your model field
                sub.categorie = cat
                sub.save()
                return JsonResponse({'success': True, 'souscategorie': model_to_dict(sub)})
            except (SousCategorie.DoesNotExist, Category.DoesNotExist):
                return JsonResponse({'success': False, 'error': 'Sous-catégorie ou catégorie non trouvée.'})
        elif action == 'delete':
            sub_id = request.POST.get('id')
            try:
                sub = SousCategorie.objects.get(id=sub_id)
                sub.delete()
                return JsonResponse({'success': True})
            except SousCategorie.DoesNotExist:
                return JsonResponse({'success': False, 'error': 'Sous-catégorie non trouvée.'})
    return JsonResponse({'success': False, 'error': 'Méthode non autorisée.'})

@csrf_exempt
@login_required
@user_passes_test(is_admin_or_manager)
def equipment_crud_api(request):
    # Handles add, edit, delete for StockItem via AJAX
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add_equipment':
            name = request.POST.get('name')
            category_id = request.POST.get('category')
            sous_categorie_nom = request.POST.get('sous_categorie_nom', '')
            quantity = request.POST.get('quantity')
            status = request.POST.get('status')
            location_id = request.POST.get('location')
            if not all([name, category_id, quantity, status, location_id]):
                return JsonResponse({'success': False, 'errors': 'Tous les champs sont requis.'})
            try:
                category = Category.objects.get(id=category_id)
                location = Location.objects.get(id=location_id)
                equipment = StockItem.objects.create(
                    name=name,
                    category=category,
                    sous_categorie_nom=sous_categorie_nom,
                    quantity=int(quantity),
                    status=status,
                    location=location
                )
                return JsonResponse({'success': True, 'equipment': {
                    'id': equipment.id,
                    'name': equipment.name,
                    'category': equipment.category.name,
                    'sous_categorie_nom': equipment.sous_categorie_nom or '-',
                    'quantity': equipment.quantity,
                    'status': equipment.status,
                    'location': f"{equipment.location.name}, {equipment.location.city}"
                }})
            except Exception as e:
                return JsonResponse({'success': False, 'errors': str(e)})
        elif action == 'edit_equipment':
            eq_id = request.POST.get('equipment_id')
            name = request.POST.get('name')
            category_id = request.POST.get('category')
            sous_categorie_nom = request.POST.get('sous_categorie_nom', '')
            quantity = request.POST.get('quantity')
            status = request.POST.get('status')
            location_id = request.POST.get('location')
            try:
                equipment = StockItem.objects.get(id=eq_id)
                equipment.name = name
                equipment.category = Category.objects.get(id=category_id)
                equipment.sous_categorie_nom = sous_categorie_nom
                equipment.quantity = int(quantity)
                equipment.status = status
                equipment.location = Location.objects.get(id=location_id)
                equipment.save()
                return JsonResponse({'success': True, 'equipment': {
                    'id': equipment.id,
                    'name': equipment.name,
                    'category': equipment.category.name,
                    'sous_categorie_nom': equipment.sous_categorie_nom or '-',
                    'quantity': equipment.quantity,
                    'status': equipment.status,
                    'location': f"{equipment.location.name}, {equipment.location.city}"
                }})
            except Exception as e:
                return JsonResponse({'success': False, 'errors': str(e)})
        elif action == 'delete_equipment':
            eq_id = request.POST.get('equipment_id')
            try:
                equipment = StockItem.objects.get(id=eq_id)
                equipment.delete()
                return JsonResponse({'success': True})
            except Exception as e:
                return JsonResponse({'success': False, 'errors': str(e)})
    return JsonResponse({'success': False, 'errors': 'Méthode non autorisée.'})

@csrf_exempt
@login_required
@user_passes_test(is_admin_or_manager)
def location_crud_api(request):
    # Handles add, edit, delete for Location
    from django.forms.models import model_to_dict
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add':
            name = request.POST.get('name')
            city = request.POST.get('city')
            if not name or not city:
                return JsonResponse({'success': False, 'error': 'Nom et ville requis.'})
            loc = Location.objects.create(name=name, city=city)
            return JsonResponse({'success': True, 'location': model_to_dict(loc)})
        elif action == 'edit':
            loc_id = request.POST.get('id')
            name = request.POST.get('name')
            city = request.POST.get('city')
            try:
                loc = Location.objects.get(id=loc_id)
                loc.name = name
                loc.city = city
                loc.save()
                return JsonResponse({'success': True, 'location': model_to_dict(loc)})
            except Location.DoesNotExist:
                return JsonResponse({'success': False, 'error': 'Localisation non trouvée.'})
        elif action == 'delete':
            loc_id = request.POST.get('id')
            try:
                loc = Location.objects.get(id=loc_id)
                loc.delete()
                return JsonResponse({'success': True})
            except Location.DoesNotExist:
                return JsonResponse({'success': False, 'error': 'Localisation non trouvée.'})
    return JsonResponse({'success': False, 'error': 'Méthode non autorisée.'})

from django.views.decorators.http import require_POST

@require_POST
@login_required
@user_passes_test(is_admin)
def admin_accept_pending_user(request, pk):
    pending = get_object_or_404(UsersPending, pk=pk)
    # Create real user
    if not User.objects.filter(username=pending.username).exists() and not User.objects.filter(email=pending.email).exists():
        user = User.objects.create(
            username=pending.username,
            last_name=pending.last_name,
            first_name=pending.first_name,
            is_active=True
        )
        UserProfile.objects.create(user=user, role=pending.role)
        pending.delete()
        messages.success(request, f"Utilisateur {user.username} approuvé et ajouté.")
    else:
        messages.error(request, "Ce nom d'utilisateur ou email existe déjà.")
    return redirect('useradmin_page_current')

@require_POST
@login_required
@user_passes_test(is_admin)
def admin_decline_pending_user(request, pk):
    pending = get_object_or_404(UsersPending, pk=pk)
    pending.status = 'declined'
    pending.save()
    messages.success(request, f"Utilisateur {pending.username} marqué comme refusé.")
    return redirect('useradmin_page_current')

@login_required
def equipment_request_api(request):
    """Handle equipment request submission"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Method not allowed'})
    
    try:
        equipment_id = request.POST.get('equipment_id')
        quantity = int(request.POST.get('quantity', 1))
        equipment = StockItem.objects.get(id=equipment_id)
        
        if quantity > equipment.quantity:
            return JsonResponse({
                'success': False,
                'error': 'Quantité demandée supérieure au stock disponible'
            })
        
        request = EquipmentRequest.objects.create(
            user=request.user,
            equipment=equipment,
            quantity=quantity,
            status='pending'
        )
        
        return JsonResponse({'success': True, 'message': 'Demande envoyée avec succès'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@login_required
@user_passes_test(is_manager)
def approve_equipment_request(request, pk):
    """Approve equipment request"""
    eq_request = get_object_or_404(EquipmentRequest, pk=pk)
    if eq_request.status == 'pending':
        if eq_request.quantity <= eq_request.equipment.quantity:
            eq_request.status = 'approved'
            eq_request.equipment.quantity -= eq_request.quantity
            eq_request.equipment.save()
            eq_request.save()
            messages.success(request, 'Demande approuvée avec succès')
        else:
            messages.error(request, 'Stock insuffisant')
    return redirect('gestionnaire_page_current')

@login_required
@user_passes_test(is_manager)
def reject_equipment_request(request, pk):
    """Reject equipment request"""
    eq_request = get_object_or_404(EquipmentRequest, pk=pk)
    if eq_request.status == 'pending':
        eq_request.status = 'rejected'
        eq_request.save()
        messages.success(request, 'Demande refusée')
    return redirect('gestionnaire_page_current')

from django.contrib.auth import logout as django_logout
from django.shortcuts import redirect

def logout_view(request):
    tab_id = request.POST.get('tab_id') or request.GET.get('tab_id')
    logout(request)
    response = redirect('/')
    if tab_id:
        cookie_name = f'sessionid_{tab_id}'
        response.delete_cookie(cookie_name)
    return response

def get_tab_id(request):
    """
    Helper to extract tab_id from request (POST, GET, or header)
    """
    return request.POST.get('tab_id') or request.GET.get('tab_id') or request.META.get('HTTP_X_TAB_ID')

from django.http import HttpResponse, HttpResponseRedirect
from django.urls import reverse
from django.contrib import messages
import openpyxl
from openpyxl import Workbook
from .models import User, UserProfile, Category, SousCategorie, Location, StockItem, EquipmentRequest

def database_export(request):
    export_type = request.GET.get('export_type', 'all')
    wb = Workbook()
    ws_users = wb.active
    ws_users.title = "Utilisateurs"
    ws_users.append(["Nom d'utilisateur", "Prénom", "Nom", "Email", "Rôle"])
    for u in User.objects.all():
        role = getattr(u.userprofile, 'role', 'N/A') if hasattr(u, 'userprofile') else 'N/A'
        ws_users.append([u.username, u.first_name, u.last_name, u.email, role])
    ws_profiles = wb.create_sheet("Profils utilisateurs")
    ws_profiles.append(["Utilisateur", "Rôle"])
    for p in UserProfile.objects.select_related('user').all():
        ws_profiles.append([p.user.username, p.role])
    ws_cat = wb.create_sheet("Catégories")
    ws_cat.append(["Nom"])
    for c in Category.objects.all():
        ws_cat.append([c.name])
    ws_sub = wb.create_sheet("Sous-catégories")
    ws_sub.append(["Nom", "Catégorie"])
    for s in SousCategorie.objects.select_related('categorie').all():
        ws_sub.append([s.nom, s.categorie.name])
    ws_loc = wb.create_sheet("Localisations")
    ws_loc.append(["Nom", "Ville"])
    for l in Location.objects.all():
        ws_loc.append([l.name, l.city])
    ws_eq = wb.create_sheet("Équipements")
    ws_eq.append(["Nom", "Catégorie", "Sous-catégorie", "Quantité", "Statut", "Localisation"])
    for e in StockItem.objects.select_related('category', 'location').all():
        ws_eq.append([
            e.name,
            e.category.name if e.category else '',
            getattr(e, 'sous_categorie_nom', ''),
            e.quantity,
            e.status,
            f"{e.location.name}, {e.location.city}" if e.location else ''
        ])
    ws_req = wb.create_sheet("Demandes d'équipements")
    ws_req.append(["Utilisateur", "Équipement", "Quantité", "Statut", "Date"])
    for r in EquipmentRequest.objects.select_related('user', 'equipment').all():
        ws_req.append([
            r.user.username if r.user else '',
            r.equipment.name if r.equipment else '',
            r.quantity,
            r.status,
            r.created_at.strftime("%d/%m/%Y %H:%M") if r.created_at else ''
        ])
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    filename = "export.xlsx" if export_type == "all" else f"{export_type}_export.xlsx"
    response['Content-Disposition'] = f'attachment; filename={filename}'
    wb.save(response)
    return response

def database_import(request):
    if request.method == "POST":
        import_type = request.POST.get('import_type', 'all')
        file = request.FILES.get('import_file')
        if not file:
            messages.error(request, "Aucun fichier envoyé.")
            return HttpResponseRedirect(reverse('database'))
        wb = openpyxl.load_workbook(file)
        if import_type == "all":
            if "Catégories" in wb.sheetnames:
                Category.objects.all().delete()
                ws = wb["Catégories"]
                for row in ws.iter_rows(min_row=2, values_only=True):
                    if row[0]: Category.objects.create(name=row[0])
            if "Sous-catégories" in wb.sheetnames:
                SousCategorie.objects.all().delete()
                ws = wb["Sous-catégories"]
                for row in ws.iter_rows(min_row=2, values_only=True):
                    cat = Category.objects.filter(name=row[1]).first()
                    if row[0] and cat: SousCategorie.objects.create(nom=row[0], categorie=cat)
            if "Localisations" in wb.sheetnames:
                Location.objects.all().delete()
                ws = wb["Localisations"]
                for row in ws.iter_rows(min_row=2, values_only=True):
                    if row[0] and row[1]: Location.objects.create(name=row[0], city=row[1])
            if "Équipements" in wb.sheetnames:
                StockItem.objects.all().delete()
                ws = wb["Équipements"]
                for row in ws.iter_rows(min_row=2, values_only=True):
                    cat = Category.objects.filter(name=row[1]).first()
                    loc_name, loc_city = '', ''
                    if row[5]:
                        parts = row[5].split(',')
                        loc_name = parts[0].strip()
                        loc_city = parts[1].strip() if len(parts) > 1 else ''
                    loc = Location.objects.filter(name=loc_name, city=loc_city).first()
                    StockItem.objects.create(
                        name=row[0], category=cat,
                        sous_categorie_nom=row[2], quantity=row[3], status=row[4], location=loc
                    )
            if "Demandes d'équipements" in wb.sheetnames:
                EquipmentRequest.objects.all().delete()
                ws = wb["Demandes d'équipements"]
                for row in ws.iter_rows(min_row=2, values_only=True):
                    user = User.objects.filter(username=row[0]).first()
                    eq = StockItem.objects.filter(name=row[1]).first()
                    EquipmentRequest.objects.create(
                        user=user, equipment=eq, quantity=row[2], status=row[3]
                    )
            if "Utilisateurs" in wb.sheetnames:
                User.objects.all().delete()
                ws = wb["Utilisateurs"]
                for row in ws.iter_rows(min_row=2, values_only=True):
                    User.objects.create(
                        username=row[0], first_name=row[1], last_name=row[2], email=row[3]
                    )
            if "Profils utilisateurs" in wb.sheetnames:
                UserProfile.objects.all().delete()
                ws = wb["Profils utilisateurs"]
                for row in ws.iter_rows(min_row=2, values_only=True):
                    user = User.objects.filter(username=row[0]).first()
                    if user: UserProfile.objects.create(user=user, role=row[1])
        messages.success(request, "Importation réussie.")
        return HttpResponseRedirect(reverse('database'))
    return HttpResponseRedirect(reverse('database'))