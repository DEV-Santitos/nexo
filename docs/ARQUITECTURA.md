# Arquitectura de nexo.

## Patrón

Django con arquitectura **MVT (Modelo – Vista – Plantilla)**. La lógica vive en el servidor; las plantillas usan Bootstrap 5 y un poco de JavaScript (`static/js/nexo.js`). Una API REST de solo lectura (DRF + JWT) permite integraciones futuras (app móvil, frontend separado).

```
Navegador ──► urls.py ──► views.py ──► models.py ──► Base de datos (SQLite / PostgreSQL)
                 │            │
                 │            └──► templates/*.html (Bootstrap 5)
                 └──► /api/ ──► api/views.py (DRF) ──► serializers.py
```

## Estructura de carpetas

```
nexo/
├── config/                 # settings.py, urls.py raíz, wsgi/asgi
├── core/                   # Inicio, dashboards, panel admin, correo simulado, bitácora
│   ├── decorators.py       # student_required, company_required, premium_required, staff_required
│   ├── email_backend.py    # Backend de correo SIMULADO (guarda en BD)
│   ├── validators.py       # Tamaño y extensión de archivos
│   ├── context_processors.py
│   ├── management/commands/seed_demo.py
│   └── templatetags/nexo_tags.py
├── accounts/               # Usuario, instituciones, carreras, perfiles, códigos, login
├── projects/               # Proyectos, galería, línea de tiempo, equipo, guardados, comentarios
│   └── permissions.py      # Quién ve qué (ficha técnica, enlaces, comentarios)
├── challenges/             # Retos empresariales y postulaciones
├── subscriptions/          # Planes, suscripciones y pagos simulados
├── messaging/              # Conversaciones empresa ↔ estudiante y entrevistas
├── notifications/          # Notificaciones dentro de la plataforma
├── api/                    # API REST (DRF + JWT)
├── templates/              # Plantillas HTML por app + partials/
├── static/                 # css/nexo.css, js/nexo.js, vendor/ (Bootstrap e íconos)
└── docs/                   # Esta documentación
```

## Modelo de datos

```mermaid
erDiagram
    USER ||--o| STUDENT_PROFILE : tiene
    USER ||--o| COMPANY_PROFILE : tiene
    INSTITUTION ||--o{ STUDENT_PROFILE : "lista blanca"
    CAREER ||--o{ STUDENT_PROFILE : estudia
    USER ||--o{ PROJECT : "es autor"
    CATEGORY ||--o{ PROJECT : clasifica
    PROJECT ||--o{ PROJECT_MEMBER : "equipo"
    USER ||--o{ PROJECT_MEMBER : participa
    PROJECT ||--o{ PROJECT_STAGE : "línea de tiempo"
    PROJECT ||--o{ PROJECT_IMAGE : galería
    PROJECT ||--o{ COMMENT : recibe
    PROJECT ||--o{ SAVED_PROJECT : "guardado por"
    PROJECT ||--o{ PROJECT_VIEW : "visto por"
    USER ||--o{ CHALLENGE : "publica (empresa)"
    CHALLENGE ||--o{ APPLICATION : recibe
    USER ||--o{ APPLICATION : "se postula"
    PLAN ||--o{ SUBSCRIPTION : define
    USER ||--o{ SUBSCRIPTION : contrata
    SUBSCRIPTION ||--o{ PAYMENT : "pagos simulados"
    USER ||--o{ CONVERSATION : participa
    CONVERSATION ||--o{ MESSAGE : contiene
    CONVERSATION ||--o{ INTERVIEW : agenda
    USER ||--o{ NOTIFICATION : recibe
```

### Tablas principales

| Modelo | App | Campos clave |
|---|---|---|
| `User` | accounts | `email` (identificador), `role` (student/company/admin), `email_verified` |
| `Institution` | accounts | `name`, `domain` (lista blanca), `active` |
| `StudentProfile` | accounts | institución, carrera, periodo, habilidades, `verified_at`, `graduated`, teléfono privado |
| `CompanyProfile` | accounts | nombre, tipo, giro, RFC, constancia, `verification_status` |
| `EmailCode` | accounts | código de 6 dígitos, propósito, vigencia 15 min, máx. 5 intentos |
| `Project` | projects | qué/para qué/por qué, tecnologías, multimedia, ficha técnica, `technical_visibility`, `links_visibility` |
| `ProjectMember` | projects | rol en el equipo y estado de la invitación (consentimiento) |
| `ProjectStage` | projects | etapa (ideación…despliegue), fecha y descripción |
| `Challenge` / `Application` | challenges | modalidad, fecha límite, tamaño de equipo / propuesta, equipo, estado |
| `Plan` / `Subscription` / `Payment` | subscriptions | precio, periodo / vigencia, estado / referencia `SIM-…` |
| `Conversation` / `Message` / `Interview` | messaging | asunto, mensajes, fecha y modalidad de entrevista |
| `Notification` | notifications | tipo, mensaje, enlace, leída |
| `SimulatedEmail` / `ActivityLog` | core | bandeja simulada / bitácora de acciones |

## Reglas de acceso (todas se validan en el servidor)

| Contenido | Estudiante autor/equipo | Otro estudiante | Empresa gratis | Empresa Pro | Admin |
|---|---|---|---|---|---|
| Resumen, qué/para qué/por qué, galería, video, equipo | ✅ | ✅ | ✅ | ✅ | ✅ |
| Ficha técnica y línea de tiempo (`premium`, por defecto) | ✅ | ❌ | ❌ | ✅ | ✅ |
| Ficha técnica (`publico`) | ✅ | ✅ | ✅ | ✅ | ✅ |
| Repositorio y demo (`premium`) | ✅ | ❌ | ❌ | ✅ | ✅ |
| Repositorio y demo (`privado`) | ✅ | ❌ | ❌ | ❌ | ✅ |
| Comentarios técnicos | ✅ | ❌ | ❌ | ✅ | ✅ |
| Contactar / entrevistas | — | — | ❌ | ✅ | — |
| Publicar retos | — | — | 1 gratis | Ilimitados | — |
| Correo y teléfono del estudiante | ✅ (propio) | ❌ | ❌ | Solo si el estudiante respondió | Django admin |

Las reglas están en `projects/permissions.py` y en los decoradores de `core/decorators.py`. La API usa exactamente las mismas funciones.

## Flujos clave

**Acceso de estudiante (simula OAuth):** correo → se valida dominio (rechaza Gmail/Hotmail y dominios fuera de la lista blanca, acepta subdominios) → código por correo simulado → se crea o recupera la cuenta y se actualiza `verified_at` → si pasan 180 días, `student_required` redirige a revalidar (excepto egresados).

**Suscripción:** `subscriptions/utils.activate_plan()` → mismo plan: suma el periodo; plan distinto: cierra el actual y abre el nuevo; cancelar = conservar acceso hasta `end_date`. `has_premium(user)` es la única fuente de verdad.

**Notificaciones:** `notifications.utils.notify()` se llama al ver (máx. 1 por empresa/proyecto/día), guardar, comentar, invitar al equipo, postular, responder postulación, mensajes y entrevistas. Se muestran al recargar (contador en la barra).
