# nexo. — Plataforma de Vinculación Universitaria

> **Hackathon 2026 · ODS 8: Trabajo decente y crecimiento económico**
> Un "LinkedIn universitario" donde los estudiantes publican sus proyectos como evidencia de lo que saben hacer, y las empresas los encuentran, los contactan o les proponen retos reales.

![Inicio](docs/capturas/01_home.png)

## ¿Qué hace?

| Estudiante (gratis) | Empresa / Reclutador / Inversionista |
|---|---|
| Entra con su **correo institucional** (lista blanca de universidades) | Se registra con correo y contraseña, confirma su correo |
| Insignia **Estudiante Verificado** / **Egresado**, revalidación cada 6 meses | Insignia **Empresa Verificada** (RFC revisado por el admin) |
| Publica proyectos ilimitados: qué, para qué y por qué funciona, fotos, video, ficha técnica | Explora el feed con filtros y guarda proyectos (gratis) |
| Línea de tiempo del desarrollo y equipos con roles | **Primer reto gratis**; con **nexo Pro**: retos ilimitados |
| Se postula a retos solo o en equipo | **Pro:** ficha técnica, línea de tiempo, repositorio, demo, comentarios |
| Recibe notificaciones cuando una empresa ve o guarda su proyecto | **Pro:** contacto directo y solicitud de entrevistas |

Además: panel de administración con estadísticas, bitácora de actividad, API REST con JWT, términos de uso y aviso de privacidad.

### Lo único simulado

| Qué | Cómo se simula | Cómo pasarlo a real |
|---|---|---|
| **Correos** (códigos de acceso de estudiante y empresa, recuperación de contraseña, avisos) | Se guardan en la base de datos y se leen en **`/correo-simulado/`** (botón amarillo flotante) | Cambiar `EMAIL_BACKEND` a SMTP en `.env` |
| **"Continuar con Google"** | El estudiante escribe su correo institucional y recibe un código; se valida el dominio contra la lista blanca | Integrar OAuth de Google/Microsoft según el proveedor de la universidad |
| **Pago del plan Pro** | Botón "Pagar (simulado)": crea la suscripción y un recibo `SIM-XXXX`. No se piden datos de tarjeta | Integrar Stripe o Mercado Pago con webhooks |

Todo lo demás funciona de verdad.

---

## Instalación rápida (Windows, macOS o Linux)

Requisitos: **Python 3.10 o superior** y **Git**.

```bash
# 1. Clonar
git clone https://github.com/TU_USUARIO/nexo.git
cd nexo

# 2. Entorno virtual
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate

# 3. Dependencias
pip install -r requirements.txt

# 4. Configuración (opcional para desarrollo)
copy .env.example .env        # Windows
cp .env.example .env          # macOS / Linux

# 5. Base de datos + datos de demostración
python manage.py migrate
python manage.py seed_demo

# 6. Arrancar
python manage.py runserver
```

Abre **http://127.0.0.1:8000**

> La app funciona **sin internet**: Bootstrap y los íconos vienen incluidos en `static/vendor/`. Útil si el wifi del hackathon falla.

### Usuarios de demostración

| Rol | Correo | Contraseña |
|---|---|---|
| Estudiante | `estudiante@utectulancingo.edu.mx` | *(sin contraseña: pide el código y ábrelo en `/correo-simulado/`)* |
| Empresa **gratis** (para demostrar la compra de Pro) | `empresa@demo.com` | `Empresa123!` |
| Empresa **Pro** (ya pagada) | `pro@demo.com` | `Empresa123!` |
| Administrador | `admin@nexo.local` | `Admin12345!` |

Otros estudiantes demo: `maria.garcia@utectulancingo.edu.mx`, `luis.perez@uaeh.edu.mx`, `sofia.ramirez@upt.edu.mx`.
Cualquier correo `@demo.edu.mx` sirve para crear un estudiante nuevo en la demo.

Para reiniciar los datos: `python manage.py seed_demo --reset`

---

## Guion para la demo en vivo (≈5 min)

1. **Estudiante nuevo:** *Entrar → Continuar con Google* → prueba `alguien@gmail.com` (rechazado) → usa `tunombre@demo.edu.mx` → abre **Correo simulado** → copia el código → completa el perfil.
2. **Publicar proyecto** con portada, estado y el "qué, para qué y por qué"; luego agrega etapas a la **línea de tiempo** e invita a un compañero al **equipo**.
3. **Empresa gratis** (`empresa@demo.com`): explora el feed con filtros → abre un proyecto → ve la ficha técnica **bloqueada** → guarda el proyecto (el estudiante recibe notificación).
4. **Publica su primer reto gratis**. Intenta otro → le pide Pro.
5. **Compra Pro (simulado)** → ahora ve arquitectura, línea de tiempo, repositorio → **Contactar** → **Agendar entrevista**.
6. **Estudiante:** recibe notificaciones, responde el mensaje (la empresa ya ve su correo), confirma la entrevista y se **postula al reto** con su equipo.
7. **Admin** (`admin@nexo.local`): panel con estadísticas, aprobar verificación de empresa, bitácora.

---

## Pruebas automatizadas

```bash
python manage.py test
```

40 pruebas cubren: validación de dominio institucional, códigos y límite de intentos, revalidación, registro y verificación de empresa, recuperación de contraseña, bloqueo de contenido Premium, privacidad de enlaces, notificaciones, equipos con consentimiento, retos (primero gratis), pagos simulados, cancelación, mensajes, entrevistas, API con JWT y un recorrido de todas las páginas con cada rol.

---

## Documentación

| Documento | Contenido |
|---|---|
| [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md) | Estructura del proyecto, apps, modelo de datos (diagrama ER), reglas de acceso |
| [docs/REQUERIMIENTOS.md](docs/REQUERIMIENTOS.md) | Trazabilidad RF-01…RF-38, RT-01…RT-30 y RS-01…RS-10 contra el código |
| [docs/MANUAL_USUARIO.md](docs/MANUAL_USUARIO.md) | Cómo usar la plataforma por rol |
| [docs/API.md](docs/API.md) | Endpoints REST y autenticación JWT |
| [docs/GITHUB.md](docs/GITHUB.md) | Cómo subirlo a GitHub y trabajar en equipo |
| [docs/DESPLIEGUE.md](docs/DESPLIEGUE.md) | PostgreSQL, producción y respaldos |

## Stack

Python 3 · Django 5.1 (MVT) · Django REST Framework + SimpleJWT · Bootstrap 5.3 · SQLite (desarrollo) / PostgreSQL (producción) · Pillow

## Pendientes por confirmar

- [ ] Proveedor del correo institucional de la UTEC (Google o Microsoft) y su dominio exacto (se dejó `utectulancingo.edu.mx`; se cambia en *Django admin → Instituciones*).
- [ ] Logo definitivo (el nombre **nexo.** ya está aplicado).
- [ ] Precio real de los planes (se dejó $499/mes y $4,990/año; se cambia en *Django admin → Planes*).

## Equipo

Proyecto desarrollado para el Hackathon 2026. *(Agreguen aquí los nombres y carreras del equipo.)*
