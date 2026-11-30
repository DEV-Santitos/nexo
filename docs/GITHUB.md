# Subir a GitHub y trabajar en equipo

## 1. Crear el repositorio (solo una persona)

1. En GitHub: **New repository** → nombre `nexo` → **sin** README ni .gitignore (ya vienen en el proyecto).
2. En la carpeta del proyecto:

```bash
git init
git add .
git commit -m "Primera versión de nexo."
git branch -M main
git remote add origin https://github.com/TU_USUARIO/nexo.git
git push -u origin main
```

3. **Settings → Collaborators** → invita a tu equipo.

> El `.gitignore` ya excluye `db.sqlite3`, `media/`, `.env` y `venv/`. **Nunca** subas `.env` (tiene la `SECRET_KEY`).

## 2. Cada integrante

```bash
git clone https://github.com/TU_USUARIO/nexo.git
cd nexo
python -m venv venv
venv\Scripts\activate          # Windows  (source venv/bin/activate en macOS/Linux)
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

## 3. Flujo de trabajo recomendado

```bash
git checkout main
git pull                                  # trae lo último
git checkout -b feature/nombre-cambio     # una rama por tarea
# ... cambios ...
python manage.py test                     # que todo pase
git add .
git commit -m "Agrega filtro por ciudad en retos"
git push -u origin feature/nombre-cambio
```

Luego en GitHub: **Compare & pull request** → otro integrante lo revisa → **Merge**.

### Si cambian modelos

```bash
python manage.py makemigrations
python manage.py migrate
```

Suban también los archivos nuevos de `*/migrations/`. Si dos personas crean migraciones al mismo tiempo, ejecuten `python manage.py makemigrations --merge`.

### Reparto sugerido por app

| Integrante | Área |
|---|---|
| 1 | `accounts` (registro, perfiles, verificación) |
| 2 | `projects` (publicación, feed, detalle) |
| 3 | `challenges` + `messaging` |
| 4 | Diseño (`templates/`, `static/css/nexo.css`) y presentación |

## 4. Archivos que SÍ van al repositorio

`*.py`, `*/migrations/*.py`, `templates/`, `static/` (incluye `vendor/`), `docs/`, `requirements.txt`, `.env.example`, `.gitignore`, `README.md`.
