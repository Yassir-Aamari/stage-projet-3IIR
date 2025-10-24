from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.utils import timezone
from django.db.models.signals import post_save
from django.dispatch import receiver
import uuid


class Category(models.Model):
    """Catégorie d'équipement"""
    name = models.CharField(
        max_length=100, 
        unique=True,
        verbose_name="Nom",
        help_text="Nom unique de la catégorie d'équipement"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Catégorie"
        verbose_name_plural = "Catégories"
        ordering = ['name']

    def __str__(self):
        return self.name


class SousCategorie(models.Model):
    """Sous-catégorie liée à une catégorie"""
    nom = models.CharField(
        max_length=100,
        verbose_name="Nom",
        help_text="Nom de la sous-catégorie"
    )
    categorie = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='sous_categories',  # Added related_name
        verbose_name="Catégorie",
        help_text="Catégorie parente"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Sous-catégorie"
        verbose_name_plural = "Sous-catégories"
        ordering = ['nom']
        unique_together = ('nom', 'categorie')

    def __str__(self):
        return f"{self.nom} ({self.categorie.name})"


class Location(models.Model):
    """Localisation physique"""
    name = models.CharField(
        max_length=100, 
        verbose_name="Nom",
        help_text="Nom de la localisation (ex: Rack A1, Étagère 3)"
    )
    city = models.CharField(
        max_length=100, 
        verbose_name="Ville",
        help_text="Ville où se trouve la localisation"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Localisation"
        verbose_name_plural = "Localisations"
        ordering = ['city', 'name']

    def __str__(self):
        return f"{self.name}, {self.city}"


class StockItem(models.Model):
    """Élément de stock"""
    STATUS_CHOICES = [
        ('En stock', 'En stock'),
        ('Stock bas', 'Stock bas'),
        ('En rupture de stock', 'En rupture de stock'),
    ]

    name = models.CharField(
        max_length=200, 
        verbose_name="Nom",
        help_text="Nom de l'équipement"
    )
    category = models.ForeignKey(
        Category, 
        on_delete=models.CASCADE, 
        verbose_name="Catégorie",
        help_text="Catégorie de l'équipement"
    )
    sous_categorie_nom = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="Sous-catégorie (texte)",
        help_text="Nom de la sous-catégorie sélectionnée (optionnel)"
    )
    quantity = models.PositiveIntegerField(
        default=0,  # type: ignore[arg-type]
        validators=[MinValueValidator(0)],
        verbose_name="Quantité",
        help_text="Quantité disponible en stock"
    )
    location = models.ForeignKey(
        Location, 
        on_delete=models.CASCADE, 
        verbose_name="Localisation",
        help_text="Localisation physique de l'équipement"
    )
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='En stock',
        verbose_name="Statut",
        help_text="Statut automatique basé sur la quantité"
    )
    last_updated = models.DateTimeField(auto_now=True, verbose_name="Dernière mise à jour")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Élément de stock"
        verbose_name_plural = "Éléments de stock"
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        # Ensure sous_categorie_nom exists in related category's sous_categories
        if self.sous_categorie_nom:
            if not SousCategorie.objects.filter(
                categorie=self.category, 
                nom=self.sous_categorie_nom
            ).exists():
                self.sous_categorie_nom = None
        
        # Update status based on quantity
        if self.quantity == 0:
            self.status = 'En rupture de stock'
        elif self.quantity < 10:
            self.status = 'Stock bas'
        else:
            self.status = 'En stock'
        super().save(*args, **kwargs)


class EquipmentRequest(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    equipment = models.ForeignKey(
        StockItem, 
        on_delete=models.SET_NULL,  # Changed from CASCADE to SET_NULL
        null=True,
        blank=True,
        verbose_name="Équipement",
        help_text="Équipement demandé"
    )
    quantity = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'En attente'),
            ('approved', 'Approuvée'),
            ('rejected', 'Refusée')
        ],
        default='pending'
    )

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        if self.equipment:
            return f"{self.user.username} - {self.equipment.name} ({self.quantity})"
        else:
            return f"{self.user.username} - Équipement inconnu ({self.quantity})"


class StockMovement(models.Model):
    """Mouvement de stock"""
    MOVEMENT_TYPES = [
        ('in', 'Entrée'),
        ('out', 'Sortie'),
    ]

    item = models.ForeignKey(
        StockItem, 
        on_delete=models.CASCADE, 
        verbose_name="Élément",
        help_text="Équipement concerné par le mouvement"
    )
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        verbose_name="Utilisateur",
        help_text="Utilisateur qui effectue le mouvement"
    )
    movement_type = models.CharField(
        max_length=3, 
        choices=MOVEMENT_TYPES,
        verbose_name="Type de mouvement",
        help_text="Type de mouvement (entrée ou sortie)"
    )
    quantity = models.PositiveIntegerField(
        verbose_name="Quantité",
        help_text="Quantité déplacée"
    )
    date = models.DateTimeField(
        default=timezone.now, 
        verbose_name="Date",
        help_text="Date et heure du mouvement"
    )
    notes = models.TextField(
        blank=True, 
        null=True, 
        verbose_name="Notes",
        help_text="Notes supplémentaires sur le mouvement"
    )

    class Meta:
        verbose_name = "Mouvement de stock"
        verbose_name_plural = "Mouvements de stock"
        ordering = ['-date']

    def __str__(self):
        return f"{self.item.name} - {self.get_movement_type_display()} ({self.quantity})"  # type: ignore[attr-defined]


class UserProfile(models.Model):
    """Profil utilisateur étendu"""
    ROLE_CHOICES = [
        ('Employé', 'Employé'),
        ('Gestionnaire', 'Gestionnaire'),
        ('Admin', 'Admin'),
    ]

    user = models.OneToOneField(
        User, 
        on_delete=models.CASCADE, 
        verbose_name="Utilisateur",
        help_text="Utilisateur associé à ce profil"
    )
    role = models.CharField(
        max_length=20, 
        choices=ROLE_CHOICES, 
        default='Employé',
        verbose_name="Rôle",
        help_text="Rôle de l'utilisateur dans le système"
    )
    avatar = models.ImageField(
        upload_to='avatars/', 
        blank=True, 
        null=True,
        verbose_name="Avatar",
        help_text="Photo de profil de l'utilisateur"
    )
    phone = models.CharField(
        max_length=20, 
        blank=True, 
        null=True, 
        verbose_name="Téléphone",
        help_text="Numéro de téléphone de l'utilisateur"
    )
    department = models.CharField(
        max_length=100, 
        blank=True, 
        null=True, 
        verbose_name="Département",
        help_text="Département de l'utilisateur"
    )
    special_id = models.UUIDField(default=uuid.uuid4, editable=False, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Profil utilisateur"
        verbose_name_plural = "Profils utilisateurs"

    def __str__(self):
        return f"{self.user.get_full_name()} - {self.role}"  # type: ignore[attr-defined]

    def get_avatar_url(self):
        if self.avatar:
            return self.avatar.url  # type: ignore[attr-defined]
        return f"https://i.pravatar.cc/150?u={self.user.email}"  # type: ignore[attr-defined]


class Notification(models.Model):
    ACTION_CHOICES = [
        ('add', 'Ajouté'),
        ('edit', 'Modifié'),
        ('delete', 'Supprimé'),
        ('request', 'Demandé'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    role = models.CharField(max_length=20)
    action = models.CharField(max_length=10, choices=ACTION_CHOICES)
    equipment = models.ForeignKey(StockItem, on_delete=models.CASCADE, null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    extra_info = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.user.username} ({self.role}) {self.get_action_display()} {self.equipment}"


class PendingUser(models.Model):
    """Utilisateur en attente de validation"""
    username = models.CharField(
        max_length=150, 
        unique=True,
        verbose_name="Nom d'utilisateur",
        help_text="Nom d'utilisateur unique"
    )
    last_name = models.CharField(
        max_length=150,
        verbose_name="Nom",
        help_text="Nom de famille de l'utilisateur"
    )
    first_name = models.CharField(
        max_length=150,
        verbose_name="Prénom",
        help_text="Prénom de l'utilisateur"
    )
    email = models.EmailField(
        unique=True,
        verbose_name="Adresse e-mail",
        help_text="Adresse e-mail valide"
    )
    password = models.CharField(
        max_length=128,
        verbose_name="Mot de passe",
        help_text="Mot de passe pour le compte"
    )
    role = models.CharField(
        max_length=20, 
        default='Employé',
        verbose_name="Rôle",
        help_text="Rôle proposé pour l'utilisateur"
    )
    date_submitted = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de soumission",
        help_text="Date et heure de la soumission du formulaire"
    )

    class Meta:
        verbose_name = "Utilisateur en attente"
        verbose_name_plural = "Utilisateurs en attente"

    def __str__(self):
        return self.username


class UsersPending(models.Model):
    """Utilisateur en attente d'approbation par l'admin"""
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('declined', 'Refusé'),
    ]
    username = models.CharField(max_length=150, unique=True, verbose_name="Nom d'utilisateur")
    last_name = models.CharField(max_length=150, verbose_name="Nom")
    first_name = models.CharField(max_length=150, verbose_name="Prénom")
    email = models.EmailField(unique=True, verbose_name="Adresse e-mail")
    password = models.CharField(max_length=128, verbose_name="Mot de passe")
    role = models.CharField(max_length=20, default='Employé', verbose_name="Rôle")
    date_submitted = models.DateTimeField(auto_now_add=True, verbose_name="Date de soumission")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending', verbose_name="Statut")

    class Meta:
        verbose_name = "Utilisateur en attente"
        verbose_name_plural = "Utilisateurs en attente"

    def __str__(self):
        return self.username