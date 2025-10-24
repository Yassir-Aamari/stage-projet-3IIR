import io
import pandas as pd
from django.http import HttpResponse
from django.apps import apps

def export_users_data(request):
    output = io.BytesIO()
    users = apps.get_model('auth', 'User').objects.all().select_related('userprofile').values(
        'username', 'email', 'first_name', 'last_name', 'userprofile__role'
    )
    df = pd.DataFrame(list(users))
    df.fillna('', inplace=True)
    df = df.astype(str)
    df.rename(columns={'userprofile__role': 'role'}, inplace=True)
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Utilisateurs et Profils utilisateurs', index=False)
    output.seek(0)
    response = HttpResponse(
        output,
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename="users_and_profiles_export.xlsx"'
    return response

def export_inventory_data(request):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:

        models = [
            ('Equipements', 'StockItem'),
            ('Catégories', 'Category'),
            ('Sous-catégories', 'SousCategorie'),
            ('Localisations', 'Location'),
            ('Utilisateurs', 'User'),
            ('Profils utilisateurs', 'UserProfile'),
            ('Demandes', 'EquipmentRequest'),
        ]

        for sheet_name, model_name in models:
            try:
                model = apps.get_model('inventory', model_name)
                queryset = model.objects.all()
                if queryset.exists():
                    df = pd.DataFrame(list(queryset.values()))
                    df = df.astype(str)
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
            except Exception as e:
                print(f"Error with model {model_name}: {e}")

    output.seek(0)

    response = HttpResponse(
        output,
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename="ocp_inventory_export.xlsx"'
    return response
