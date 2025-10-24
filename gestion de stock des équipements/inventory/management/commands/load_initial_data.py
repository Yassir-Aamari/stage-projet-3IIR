from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from inventory.models import Category, Location, StockItem, UserProfile


class Command(BaseCommand):
    help = 'Charge les données initiales pour OCP StockFlow'

    def handle(self, *args, **options):
        self.stdout.write('Chargement des données initiales...')

        # Créer les catégories et sous-catégories
        categories_data = [
            ('Équipement Réseau', None),
            ('Switch', 'Équipement Réseau'),
            ('Routeur', 'Équipement Réseau'),
            ('Serveurs', None),
            ('Serveur Applicatif', 'Serveurs'),
            ('Serveur de Fichiers', 'Serveurs'),
            ('Câblage', None),
            ('Câble Fibre Optique', 'Câblage'),
            ('Câble Ethernet', 'Câblage'),
            ('Alimentations', None),
            ('Onduleur', 'Alimentations'),
            ('Périphériques', None),
            ('Imprimante', 'Périphériques'),
        ]

        categories = {}
        for cat_name, parent_name in categories_data:
            # Ignore parent_name since Category has no parent field
            category, created = Category.objects.get_or_create(name=cat_name)
            categories[cat_name] = category
            if created:
                self.stdout.write(f'  ✓ Catégorie créée: {cat_name}')

        # Créer les localisations marocaines
        locations_data = [
            ('Rack A1, Étagère 3', 'Casablanca'),
            ('Rack B2, Étagère 1', 'Rabat'),
            ('Bac C5', 'Marrakech'),
            ('Rack A1, Étagère 5', 'Tanger'),
            ('Banc Technique 1', 'Agadir'),
            ('Rack D3, Étagère 2', 'Fès'),
            ('Salle Réseau', 'Laâyoune'),
            ('Salle Serveurs', 'Oujda'),
            ('Bureau IT', 'Dakhla'),
        ]

        locations = {}
        for loc_name, city in locations_data:
            location, created = Location.objects.get_or_create(
                name=loc_name,
                city=city
            )
            locations[f"{loc_name}, {city}"] = location
            if created:
                self.stdout.write(f'  ✓ Localisation créée: {loc_name}, {city}')

        # Créer les utilisateurs de test
        users_data = [
            {
                'username': 'admin',
                'email': 'admin@ocp.ma',
                'first_name': 'Admin',
                'last_name': 'OCP',
                'password': 'admin123',
                'role': 'Admin'
            },
            {
                'username': 'manager',
                'email': 'manager@ocp.ma',
                'first_name': 'Manager',
                'last_name': 'OCP',
                'password': 'manager123',
                'role': 'Gestionnaire'
            },
            {
                'username': 'employee',
                'email': 'employee@ocp.ma',
                'first_name': 'Employee',
                'last_name': 'OCP',
                'password': 'employee123',
                'role': 'Employé'
            }
        ]

        for user_data in users_data:
            user, created = User.objects.get_or_create(
                username=user_data['username'],
                defaults={
                    'email': user_data['email'],
                    'first_name': user_data['first_name'],
                    'last_name': user_data['last_name'],
                }
            )
            if created:
                user.set_password(user_data['password'])
                user.save()
                
                # Créer le profil utilisateur
                UserProfile.objects.create(
                    user=user,
                    role=user_data['role']
                )
                self.stdout.write(f'  ✓ Utilisateur créé: {user_data["username"]} ({user_data["role"]})')

        # Créer des équipements marocains de test
        equipment_data = [
            {
                'name': 'Switch Cisco Catalyst 2960',
                'category': 'Switch',
                'quantity': 15,
                'location': 'Salle Réseau, Laâyoune',
                'status': 'En stock'
            },
            {
                'name': 'Routeur Huawei AR169',
                'category': 'Routeur',
                'quantity': 5,
                'location': 'Salle Réseau, Laâyoune',
                'status': 'Stock bas'
            },
            {
                'name': 'Serveur Dell PowerEdge R740',
                'category': 'Serveur Applicatif',
                'quantity': 8,
                'location': 'Salle Serveurs, Oujda',
                'status': 'En stock'
            },
            {
                'name': 'Imprimante HP LaserJet Pro',
                'category': 'Imprimante',
                'quantity': 3,
                'location': 'Bureau IT, Dakhla',
                'status': 'Stock bas'
            },
            {
                'name': 'Onduleur APC Smart-UPS',
                'category': 'Onduleur',
                'quantity': 2,
                'location': 'Rack B2, Étagère 1, Rabat',
                'status': 'Stock bas'
            },
            {
                'name': 'Câble Fibre Optique OM3 10m',
                'category': 'Câble Fibre Optique',
                'quantity': 50,
                'location': 'Bac C5, Marrakech',
                'status': 'En stock'
            },
            {
                'name': 'Câble Ethernet Cat6 (3m)',
                'category': 'Câble Ethernet',
                'quantity': 300,
                'location': 'Bac C5, Marrakech',
                'status': 'En stock'
            },
        ]

        for eq_data in equipment_data:
            category = categories[eq_data['category']]
            location = locations[eq_data['location']]
            equipment, created = StockItem.objects.get_or_create(
                name=eq_data['name'],
                defaults={
                    'category': category,
                    'quantity': eq_data['quantity'],
                    'location': location,
                    'status': eq_data['status']
                }
            )
            if created:
                self.stdout.write(f'  ✓ Équipement créé: {eq_data["name"]}')

        # Créer des sous-catégories marocaines
        sous_categories_data = [
            {'name': 'Alimentations interne', 'categorie': 'Alimentations'},
            {'name': 'Switch manageable', 'categorie': 'Switch'},
            {'name': 'Switch non-manageable', 'categorie': 'Switch'},
            {'name': 'Serveur de base de données', 'categorie': 'Serveurs'},
            {'name': 'Imprimante laser', 'categorie': 'Imprimante'},
        ]
        from inventory.models import SousCategorie
        sous_categories = {}
        for sc_data in sous_categories_data:
            cat = categories.get(sc_data['categorie'])
            if cat:
                sc, created = SousCategorie.objects.get_or_create(nom=sc_data['name'], categorie=cat)
                sous_categories[sc_data['name']] = sc
                if created:
                    self.stdout.write(f'  ✓ Sous-catégorie créée: {sc_data["name"]} (catégorie: {sc_data["categorie"]})')

        # Créer des sous-catégories d'exemple
        from inventory.models import SousCategorie
        sous_categories_examples = [
            {'nom': 'Switch manageable', 'categorie': 'Switch'},
            {'nom': 'Switch non-manageable', 'categorie': 'Switch'},
            {'nom': 'Routeur VPN', 'categorie': 'Routeur'},
            {'nom': 'Serveur de base de données', 'categorie': 'Serveurs'},
            {'nom': 'Imprimante laser', 'categorie': 'Imprimante'},
            {'nom': 'Onduleur rackable', 'categorie': 'Onduleur'},
            {'nom': 'Câble Cat6', 'categorie': 'Câble Ethernet'},
            {'nom': 'Câble OM3', 'categorie': 'Câble Fibre Optique'},
        ]
        for sc in sous_categories_examples:
            cat = categories.get(sc['categorie'])
            if cat:
                SousCategorie.objects.get_or_create(nom=sc['nom'], categorie=cat)

        # Créer des demandes d'équipement marocaines
        from inventory.models import EquipmentRequest
        demandes_data = [
            {
                'user': User.objects.get(username='employee'),
                'equipment': StockItem.objects.filter(quantity__gt=0).first(),
                'quantity': 2,
                'status': 'pending',
                'info_text': 'Besoin urgent pour le projet Safi.'
            },
            {
                'user': User.objects.get(username='manager'),
                'equipment': StockItem.objects.filter(quantity__gt=5).last(),
                'quantity': 5,
                'status': 'approved',
                'info_text': 'Pour le nouveau bureau à Casablanca.'
            },
            {
                'user': User.objects.get(username='admin'),
                'equipment': StockItem.objects.filter(quantity__gt=0).first(),
                'quantity': 1,
                'status': 'rejected',
                'info_text': 'Stock insuffisant pour la demande.'
            },
        ]
        for demande in demandes_data:
            req, created = EquipmentRequest.objects.get_or_create(
                user=demande['user'],
                equipment=demande['equipment'],
                defaults={
                    'quantity': demande['quantity'],
                    'status': demande['status'],
                    'info_text': demande['info_text']
                }
            )
            if created:
                self.stdout.write(f'  ✓ Demande créée: {req.user.username} pour {req.equipment.name} ({req.status})')

        # Créer des mouvements de stock marocains
        from inventory.models import StockMovement
        mouvements_data = [
            {
                'item': StockItem.objects.filter(quantity__gt=0).first(),
                'user': User.objects.get(username='manager'),
                'movement_type': 'in',
                'quantity': 10,
                'notes': 'Réception de matériel pour le site de Jorf Lasfar.'
            },
            {
                'item': StockItem.objects.filter(quantity__gt=0).last(),
                'user': User.objects.get(username='employee'),
                'movement_type': 'out',
                'quantity': 3,
                'notes': 'Sortie pour maintenance à Khouribga.'
            },
            {
                'item': StockItem.objects.filter(quantity__gt=0).first(),
                'user': User.objects.get(username='admin'),
                'movement_type': 'out',
                'quantity': 1,
                'notes': 'Prêt temporaire pour démonstration à Rabat.'
            },
        ]
        for mouvement in mouvements_data:
            mv, created = StockMovement.objects.get_or_create(
                item=mouvement['item'],
                user=mouvement['user'],
                movement_type=mouvement['movement_type'],
                quantity=mouvement['quantity'],
                defaults={
                    'notes': mouvement['notes']
                }
            )
            if created:
                self.stdout.write(f'  ✓ Mouvement de stock créé: {mv.item.name} ({mv.get_movement_type_display()}) par {mv.user.username}')

        # Remplir les sous-catégories pour les éléments de stock existants
        from inventory.models import StockItem, SousCategorie
        for item in StockItem.objects.all():
            if not item.sous_categorie_nom:
                # Chercher une sous-catégorie correspondant à la catégorie de l'item
                souscat = SousCategorie.objects.filter(categorie=item.category).first()
                if souscat:
                    item.sous_categorie_nom = souscat.nom
                    item.save()
        
        self.stdout.write(
            self.style.SUCCESS('✓ Données initiales chargées avec succès!')
        )
        self.stdout.write('\nComptes de test créés:')
        self.stdout.write('  - admin/admin123 (Admin)')
        self.stdout.write('  - manager/manager123 (Gestionnaire)')
        self.stdout.write('  - employee/employee123 (Employé)')