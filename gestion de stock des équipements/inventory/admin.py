from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from .models import Category, SousCategorie, Location, StockItem, EquipmentRequest, StockMovement, UserProfile, UsersPending, Notification


# Custom admin classes
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)


class LocationAdmin(admin.ModelAdmin):
    list_display = ('name', 'city')
    search_fields = ('name', 'city')


class SousCategorieAdmin(admin.ModelAdmin):
    list_display = ('nom', 'categorie')
    list_filter = ('categorie',)
    search_fields = ('nom', 'categorie__name')


class StockItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'sous_categorie_nom', 'quantity', 'status', 'location')
    list_filter = ('category', 'status', 'location')
    search_fields = ('name', 'sous_categorie_nom')


class EquipmentRequestAdmin(admin.ModelAdmin):
    list_display = ('user_full_name', 'equipment', 'quantity', 'status', 'created_at')
    list_filter = ('status',)

    def user_full_name(self, obj):
        return f"{obj.user.first_name} {obj.user.last_name}"
    user_full_name.short_description = 'Utilisateur'


# Register models with their admin classes
admin.site.register(Category, CategoryAdmin)
admin.site.register(Location, LocationAdmin)
admin.site.register(StockItem, StockItemAdmin)
admin.site.register(EquipmentRequest, EquipmentRequestAdmin)
admin.site.register(StockMovement)
admin.site.register(UserProfile)
admin.site.register(Notification)
admin.site.register(SousCategorie, SousCategorieAdmin)


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profil utilisateur'


class CustomUserAdmin(UserAdmin):
    inlines = (UserProfileInline,)
    list_display = ['username', 'email', 'first_name', 'last_name', 'get_role', 'is_staff']
    list_filter = ['is_staff', 'is_superuser', 'is_active', 'userprofile__role']
    search_fields = ['username', 'first_name', 'last_name', 'email']

    def get_role(self, obj):
        try:
            return obj.userprofile.role
        except UserProfile.DoesNotExist:
            return 'Non défini'
    get_role.short_description = 'Rôle'


@admin.register(UsersPending)
class UsersPendingAdmin(admin.ModelAdmin):
    list_display = ['username', 'email', 'role', 'status', 'date_submitted']
    list_filter = ['status', 'role']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    ordering = ['-date_submitted']


# Re-register UserAdmin
admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)

# Customize admin site
admin.site.site_header = "OCP StockFlow Administration"
admin.site.site_title = "OCP StockFlow Admin"
admin.site.index_title = "Gestion de Stock OCP"