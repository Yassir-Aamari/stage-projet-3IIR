# OCP StockFlow - Gestion de Stock des Équipements

Un système complet de gestion d'inventaire développé avec Django pour OCP (Office Chérifien des Phosphates).

---

## 🚀 Fonctionnalités

### 🔐 Authentification et Rôles
- Système de connexion/inscription sécurisé
- Rôles utilisateurs : Employé, Gestionnaire, Admin
- Permissions basées sur les rôles dans toute l'application

### 📊 Tableau de Bord
- Statistiques en temps réel (total équipements, stock bas, rupture)
- Demandes en attente pour les gestionnaires
- Vue d'ensemble personnalisée selon le rôle

### 🏗️ Gestion des Équipements
- CRUD complet pour les éléments de stock
- Recherche et filtrage avancés
- Mouvements de stock (entrée/sortie)
- Historique des mouvements
- Statuts automatiques (En stock, Stock bas, En rupture)

### 📋 Demandes d'Équipement
- Système de demandes pour les employés
- Approbation/refus par les gestionnaires
- Suivi des demandes en temps réel

### 📂 Organisation
- Gestion des catégories d'équipements
- Gestion des localisations avec villes
- Interface intuitive pour l'organisation

### 👥 Gestion des Utilisateurs (Admin)
- Création/modification de comptes utilisateurs
- Attribution de rôles
- Gestion des profils

### 📈 Rapports et Analyses
- Graphiques interactifs avec Chart.js
- Statistiques par catégorie et localisation
- Visualisation des niveaux de stock

---

## 🛠️ Technologies Utilisées

- Backend : Django 5.0.2
- Frontend : HTML5, CSS3, JavaScript
- Framework CSS : Bootstrap 5.3.0
- Base de données : SQLite (développement)
- Icônes : Bootstrap Icons
- Graphiques : Chart.js
- Formulaires : Django Crispy Forms

---

## 📋 Prérequis

- Python 3.8 ou supérieur
- pip (gestionnaire de paquets Python)

---

## 🚀 Installation et Configuration

### 1. Cloner le projet
```bash
git clone <repository-url>
cd gestion-de-stock-des-equipements
```

### 2. Créer un environnement virtuel
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. Installer les dépendances

Installez les bibliothèques nécessaires avec la commande suivante :

```bash
pip install -r requirements.txt
```

Si vous souhaitez installer manuellement les principales bibliothèques, voici les commandes :

```bash
pip install django==5.0.2
pip install djangorestframework
pip install djangorestframework-simplejwt
pip install django-crispy-forms
pip install crispy-bootstrap5
pip install django-widget-tweaks
pip install pandas
```

### 4. Configurer la base de données
```bash
python manage.py makemigrations
python manage.py migrate
```

### 5. Charger les données initiales
```bash
python manage.py load_initial_data
```

### 6. Créer un superutilisateur (optionnel)
```bash
python manage.py createsuperuser
```

### 7. Lancer le serveur de développement
```bash
python manage.py runserver
```

L'application sera accessible à l'adresse : http://127.0.0.1:8000/

---

## 👤 Comptes de Test

Les données initiales créent automatiquement 3 comptes de test :

| Utilisateur | Mot de passe | Rôle        |
|-------------|--------------|-------------|
| admin       | admin123     | Admin       |
| manager     | manager123   | Gestionnaire|
| employee    | employee123  | Employé     |

---

## 📁 Structure du Projet

```
gestion-de-stock-des-equipements/
├── ocp_stockflow/          # Configuration principale Django
│   ├── settings.py         # Paramètres de l'application
│   ├── urls.py             # URLs principales
│   └── wsgi.py             # Configuration WSGI
├── inventory/              # Application principale
│   ├── models.py           # Modèles de données
│   ├── views.py            # Vues de l'application
│   ├── forms.py            # Formulaires
│   ├── admin.py            # Interface d'administration
│   └── urls.py             # URLs de l'application
├── templates/              # Templates HTML
│   ├── base.html           # Template de base
│   └── inventory/          # Templates spécifiques
├── static/                 # Fichiers statiques (CSS, JS, images)
├── media/                  # Fichiers uploadés
├── requirements.txt        # Dépendances Python
└── manage.py               # Script de gestion Django
```

---

## 🔧 Configuration

### Variables d'environnement

Créez un fichier `.env` à la racine du projet avec les variables suivantes :

```env
SECRET_KEY=votre-clé-secrète-django
DEBUG=True
DATABASE_URL=sqlite:///db.sqlite3
```

### Base de données

Par défaut, l'application utilise SQLite. Pour la production, configurez une base de données PostgreSQL ou MySQL dans `settings.py`.

---

## 🎨 Personnalisation

### Couleurs OCP

Les couleurs de l'entreprise sont définies dans `templates/base.html` :

```css
:root {
    --ocp-primary: #4CAF50;
    --ocp-secondary: #2E7D32;
    --ocp-accent: #A5D6A7;
}
```

### Logo et branding

Modifiez le logo OCP dans `templates/base.html` et personnalisez les éléments de branding selon vos besoins.

---

## 📊 Fonctionnalités par Rôle

### 👤 Employé

- Consulter la liste des équipements
- Faire des demandes d'équipement
- Voir son profil personnel

### 👨‍💼 Gestionnaire

- Toutes les fonctionnalités Employé
- Gérer les équipements (CRUD)
- Approuver/refuser les demandes
- Gérer les catégories et localisations
- Voir les rapports et analyses
- Enregistrer les mouvements de stock

### 👑 Admin

- Toutes les fonctionnalités Gestionnaire
- Gérer les utilisateurs
- Accès complet au système

---

## 🔒 Sécurité

- Authentification : Système de connexion Django sécurisé
- Permissions : Contrôle d'accès basé sur les rôles
- CSRF Protection : Protection contre les attaques CSRF
- Validation : Validation des formulaires côté serveur
- Sessions : Gestion sécurisée des sessions utilisateur

---

## 🚀 Déploiement

### Développement

```bash
python manage.py runserver
```

### Production

1. Configurer une base de données de production
2. Modifier `DEBUG = False` dans `settings.py`
3. Configurer les variables d'environnement
4. Collecter les fichiers statiques :

```bash
python manage.py collectstatic
```

5. Utiliser un serveur WSGI comme Gunicorn

---

## 📝 Tests

Le projet ne contient pas encore de tests automatisés. Il est recommandé de tester manuellement les fonctionnalités principales :

- Connexion/déconnexion
- Gestion des équipements (CRUD)
- Demandes d'équipement et approbation/refus
- Gestion des utilisateurs (Admin)
- Navigation et affichage des tableaux de bord

---

## 🤝 Contribution

1. Fork le projet
2. Créer une branche pour votre fonctionnalité
3. Commiter vos changements
4. Pousser vers la branche
5. Ouvrir une Pull Request

---

## 📄 Licence

Ce projet est développé pour OCP (Office Chérifien des Phosphates).

---

## 📞 Support

Pour toute question ou problème, contactez l'équipe de développement.

---

**OCP StockFlow** - Gestion intelligente de votre inventaire d'équipements
