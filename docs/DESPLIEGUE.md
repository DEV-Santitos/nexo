# Despliegue y operación

## PostgreSQL

1. Crea la base: `CREATE DATABASE nexo;`
2. En `.env`:

```
DB_ENGINE=postgres
DB_NAME=nexo
DB_USER=postgres
DB_PASSWORD=tu_clave
DB_HOST=localhost
DB_PORT=5432
```

3. `python manage.py migrate` y `python manage.py seed_demo` (o `createsuperuser` en producción).

## Producción (Render, Railway, PythonAnywhere, un VPS…)

Variables mínimas en `.env`:

```
DEBUG=False
SECRET_KEY=<cadena larga aleatoria>
ALLOWED_HOSTS=tu-dominio.com
CSRF_TRUSTED_ORIGINS=https://tu-dominio.com
SIMULATED_INBOX_ENABLED=False
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.tuproveedor.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=...
EMAIL_HOST_PASSWORD=...
```

Generar una SECRET_KEY:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Pasos:

```bash
pip install -r requirements.txt gunicorn
python manage.py migrate
python manage.py collectstatic --noinput
gunicorn config.wsgi
```

Con `DEBUG=False` se activan automáticamente: redirección a HTTPS, cookies seguras, HSTS y `nosniff`. Los archivos de `media/` deben servirse con el servidor web (Nginx) o moverse a S3/Cloudinary.

Revisión de seguridad de Django: `python manage.py check --deploy`

## Respaldos (RT-28)

```bash
# SQLite / cualquier motor (formato Django)
python manage.py dumpdata --exclude contenttypes --exclude auth.permission --indent 2 > respaldo.json
python manage.py loaddata respaldo.json

# PostgreSQL
pg_dump -U postgres nexo > respaldo_$(date +%F).sql
psql -U postgres nexo < respaldo_2026-12-01.sql
```

Respalda también la carpeta `media/` (fotos, videos y PDFs).
