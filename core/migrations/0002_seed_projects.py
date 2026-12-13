from django.db import migrations

PROJECTS = [
    ("Lakeview Villa – Chennai", "Chennai", 3200, "residential", "projects/pr1.png"),
    (
        "Metro Business Hub- Bangalore",
        "Bangalore",
        12000,
        "commercial",
        "projects/pr2.png",
    ),
    ("Green Meadows Residence", "Coimbatore", 2400, "residential", "projects/pr3.png"),
    ("Skyline Retail Plaza", "Hyderabad", 8500, "commercial", "projects/pr4.png"),
    ("Heritage Home Renovation", "Chennai", 1800, "renovation", "projects/pr5.png"),
    ("Urban Heights Apartments", "Chennai", 15000, "residential", "projects/pr6.png"),
]


def seed(apps, schema_editor):
    Project = apps.get_model("core", "Project")
    for i, (t, c, a, cat, img) in enumerate(PROJECTS, start=1):
        Project.objects.get_or_create(
            title=t,
            defaults=dict(city=c, area_sqft=a, category=cat, image=img, order=i),
        )


def unseed(apps, schema_editor):
    apps.get_model("core", "Project").objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0001_initial")]
    operations = [migrations.RunPython(seed, unseed)]
