# API REST

Base: `/api/` · Autenticación: **JWT** (Bearer) o sesión del navegador · Formato: JSON · Paginación de 20 elementos.

> Los estudiantes no tienen contraseña, así que el JWT está pensado para empresas e integraciones. Desde el navegador, cualquier usuario con sesión puede consultar la API.

## Obtener token

```http
POST /api/token/
Content-Type: application/json

{"email": "pro@demo.com", "password": "Empresa123!"}
```

Respuesta: `{"access": "...", "refresh": "..."}` (access dura 30 min, refresh 1 día).
Renovar: `POST /api/token/refresh/` con `{"refresh": "..."}`.

## Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/yo/` | Datos del usuario autenticado y si tiene Pro |
| GET | `/api/proyectos/` | Proyectos publicados. Filtros: `?q=texto&status=prototipo` |
| GET | `/api/proyectos/{id}/` | Detalle de un proyecto |
| GET | `/api/retos/` | Retos abiertos |
| GET | `/api/retos/{id}/` | Detalle de un reto |

La API respeta las mismas reglas que la web: `architecture`, `technical_requirements`, `impact_metrics`, `documentation` y `timeline` solo aparecen si el usuario puede ver la ficha técnica; `repo_url` y `demo_url` solo si puede ver los enlaces.

## Ejemplo con curl

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/token/ \
  -H "Content-Type: application/json" \
  -d '{"email":"pro@demo.com","password":"Empresa123!"}' | python -c "import sys,json;print(json.load(sys.stdin)['access'])")

curl -H "Authorization: Bearer $TOKEN" "http://127.0.0.1:8000/api/proyectos/?q=django"
```
