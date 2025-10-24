from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):

    dependencies = [
        ('inventory', '0002_remove_equipmentrequest_quantity_changed_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='stockitem',
            name='souscategorie',
            field=models.ForeignKey(
                to='inventory.souscategorie',
                on_delete=django.db.models.deletion.SET_NULL,
                null=True,
                blank=True,
                default=None,
                verbose_name="Sous-Équipement",
                help_text="Sous-catégorie de l'équipement (optionnel)"
            ),
        ),
    ]
