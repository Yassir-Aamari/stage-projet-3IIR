from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Category, SousCategorie, Location, StockItem, EquipmentRequest, StockMovement, UserProfile


class UserRegistrationForm(UserCreationForm):
    """Formulaire d'inscription utilisateur"""
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=30, required=True, label="Prénom")
    last_name = forms.CharField(max_length=30, required=True, label="Nom")
    role = forms.ChoiceField(
        choices=UserProfile.ROLE_CHOICES,
        initial='Employé',
        label="Rôle"
    )

    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name', 'password1', 'password2')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        
        if commit:
            user.save()
            # Créer le profil utilisateur
            UserProfile.objects.create(
                user=user,
                role=self.cleaned_data['role']
            )
        return user


class CategoryForm(forms.ModelForm):
    """Formulaire pour les catégories"""
    class Meta:
        model = Category
        fields = ['name']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nom de la catégorie'
            })
        }


class SousCategorieForm(forms.ModelForm):
    """Formulaire pour les sous-catégories"""
    class Meta:
        model = SousCategorie
        fields = ['nom', 'categorie']  # <-- use 'nom' instead of 'name'
        widgets = {
            'nom': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nom de la sous-catégorie'
            }),
            'categorie': forms.Select(attrs={
                'class': 'form-select'
            })
        }


class LocationForm(forms.ModelForm):
    """Formulaire pour les localisations"""
    class Meta:
        model = Location
        fields = ['name', 'city']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nom de la localisation'
            }),
            'city': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ville'
            })
        }


class StockItemForm(forms.ModelForm):
    """Formulaire pour les éléments de stock"""
    # Optionally, you can override sous_categorie_nom as a ChoiceField and populate choices in the view
    # sous_categorie_nom = forms.ChoiceField(choices=[], required=False)

    class Meta:
        model = StockItem
        fields = [
            'name', 'category', 'sous_categorie_nom', 'quantity', 'location', 'status'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nom de l\'équipement'
            }),
            'category': forms.Select(attrs={
                'class': 'form-select'
            }),
            'sous_categorie_nom': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nom de la sous-catégorie'
            }),
            'quantity': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'location': forms.Select(attrs={
                'class': 'form-select'
            }),
            'status': forms.Select(attrs={
                'class': 'form-select'
            })
        }


class StockMovementForm(forms.ModelForm):
    """Formulaire pour les mouvements de stock"""
    class Meta:
        model = StockMovement
        fields = ['movement_type', 'quantity', 'notes']
        widgets = {
            'movement_type': forms.Select(attrs={
                'class': 'form-select'
            }),
            'quantity': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Notes optionnelles...'
            })
        }

    def clean_quantity(self):
        quantity = self.cleaned_data['quantity']
        if quantity <= 0:
            raise forms.ValidationError("La quantité doit être supérieure à 0.")
        return quantity


class EquipmentRequestForm(forms.ModelForm):
    """Formulaire pour les demandes d'équipement"""
    class Meta:
        model = EquipmentRequest
        fields = ['equipment', 'quantity']  # Updated field names
        widgets = {
            'equipment': forms.Select(attrs={'class': 'form-control'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'})
        }


class UserProfileForm(forms.ModelForm):
    """Formulaire pour le profil utilisateur"""
    class Meta:
        model = UserProfile
        fields = ['role', 'phone', 'department', 'avatar']
        widgets = {
            'role': forms.Select(attrs={
                'class': 'form-select'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Numéro de téléphone'
            }),
            'department': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Département'
            }),
            'avatar': forms.FileInput(attrs={
                'class': 'form-control'
            })
        }


class UserForm(forms.ModelForm):
    """Formulaire pour les informations utilisateur"""
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email']
        widgets = {
            'username': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': "Nom d'utilisateur"
            }),
            'first_name': forms.TextInput(attrs={
                'class': 'form-control'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control'
            })
        }


class SearchForm(forms.Form):
    """Formulaire de recherche"""
    search = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Rechercher...'
        })
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        required=False,
        empty_label="Toutes les catégories",
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    location = forms.ModelChoiceField(
        queryset=Location.objects.all(),
        required=False,
        empty_label="Toutes les localisations",
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )