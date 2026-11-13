# Exploring the models in the Django shell (Unit V)

Start the shell:

```bash
python manage.py shell
```

## Imports

```python
from django.contrib.auth.models import User, Group
from django.db.models import Count, Q, F
from products.models import Manufacturer, Category, Product, ProductUnit
from verification.models import ScanLog, CounterfeitReport
```

## INSERT

```python
user = User.objects.create_user("acme", "acme@example.com", "Acme@12345")
user.groups.add(Group.objects.get(name="Manufacturers"))

acme = Manufacturer.objects.create(
    user=user, company_name="Acme Pharma", registration_number="ACME2026IN",
    contact_email="acme@example.com", is_verified=True,
)
pharma, created = Category.objects.get_or_create(name="Pharmaceuticals")  # slug auto-generated
tablet = Product.objects.create(manufacturer=acme, category=pharma,
                                name="Paracetamol 500mg", sku="ACM-PCM-500", mrp=35)

# serial, secret code and HMAC signature are generated automatically
unit = ProductUnit.objects.create(product=tablet, batch_number="B-01")
unit.serial_number, unit.secret_code
```

## READ / query with the ORM

```python
Product.objects.all()
Product.objects.filter(mrp__lt=1000).order_by("name")
Product.objects.get(sku="ACM-PCM-500")

# Following foreign keys
tablet.manufacturer.company_name          # forward
acme.products.all()                       # reverse (related_name="products")
ProductUnit.objects.filter(product__manufacturer__company_name="Acme Pharma")

# Q objects (OR)
Product.objects.filter(Q(name__icontains="para") | Q(sku__startswith="ACM"))

# Aggregation
Product.objects.annotate(n_units=Count("units")).values("name", "n_units")
ScanLog.objects.values("result").annotate(total=Count("id"))

# Custom queryset methods
ProductUnit.objects.flagged()
ProductUnit.objects.never_verified().count()

# Check a code
unit.check_code(unit.secret_code)   # True
unit.check_code("WRONG123")         # False
```

## UPDATE

```python
tablet.mrp = 40
tablet.save()

# bulk update (single SQL query)
ProductUnit.objects.filter(batch_number="B-01").update(status=ProductUnit.Status.RECALLED)

# atomic increment with F()
ProductUnit.objects.filter(pk=unit.pk).update(verify_count=F("verify_count") + 1)
```

## DELETE

```python
unit.delete()
Product.objects.filter(is_active=False).delete()
tablet.delete()          # cascades to all its ProductUnits
```

## See the SQL Django generates

```python
print(Product.objects.filter(mrp__gt=100).query)
```
