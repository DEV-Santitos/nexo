# Trazabilidad de requerimientos

Estado: ✅ implementado · 🟡 simulado o parcial (se explica) · ⏭️ fuera del alcance del prototipo

## Requerimientos funcionales

| ID | Requerimiento | Estado | Dónde |
|---|---|---|---|
| RF-01 | Registro de estudiantes con cuenta institucional | 🟡 | `accounts/views.py: student_start, student_code`. Se simula "Continuar con Google" con correo + código |
| RF-02 | Validación institucional automática | ✅ | `Institution.match_email`, `StudentEmailForm` (lista blanca, rechaza correos personales) |
| RF-03 | Registro de empresas | ✅ | `company_register` (correo + contraseña) |
| RF-04 | Verificación de empresas (correo, RFC, sitio web) | ✅ | `company_verify`, `company_verification`, aprobación en `core:review_company` |
| RF-05 | Inicio y cierre de sesión | ✅ | `student_code`, `company_login`, `logout_view` (POST) |
| RF-06 | Recuperación de contraseña de empresas | ✅ | Vistas de Django en `accounts/urls.py`; el enlace llega al correo simulado |
| RF-07 | Gestión de perfiles académicos | ✅ | `profile_edit` + `StudentProfileForm` |
| RF-08 | Gestión de perfiles empresariales | ✅ | `profile_edit` + `CompanyProfileForm` |
| RF-09 | Insignia de estudiante verificado | ✅ | `partials/_student_badge.html` (Verificado / Egresado) |
| RF-10 | Publicación de proyectos | ✅ | `projects:create` |
| RF-11 | Información de proyectos | ✅ | Modelo `Project` (título, descripción, categoría, problemática, objetivo, justificación, funcionamiento, tecnologías) |
| RF-12 | Estado del proyecto | ✅ | `Project.Status` (En desarrollo, Prototipo, Finalizado) |
| RF-13 | Galería multimedia | ✅ | Portada, galería (`projects:gallery`), video de YouTube o archivo |
| RF-14 | Editar, consultar y eliminar proyectos | ✅ | `projects:edit`, `detail`, `delete`, `mine` |
| RF-15 | Portafolio en el perfil | ✅ | `accounts:student_public` |
| RF-16 | Feed principal | ✅ | `projects:feed` (tarjetas con portada, autor verificado, resumen) |
| RF-17 | Búsqueda por palabras clave | ✅ | Parámetro `q` (título, resumen, tecnologías, problemática, categoría) |
| RF-18 | Filtros dinámicos | ✅ | Carrera, universidad, categoría y estado |
| RF-19 | Guardar proyectos favoritos | ✅ | `projects:toggle_save`, `projects:saved` |
| RF-20 | Notificación de visualización | ✅ | `projects:detail` (una por empresa/proyecto/día) |
| RF-21 | Notificación de guardado | ✅ | `projects:toggle_save` |
| RF-22 | Acceso gratuito para estudiantes | ✅ | Sin límites para el rol estudiante |
| RF-23 | Exploración gratuita para empresas | ✅ | Feed y resúmenes sin suscripción |
| RF-24 | Gestión de suscripciones | 🟡 | `subscriptions:*` contratar, renovar, cambiar, cancelar, reactivar. **Cobro simulado** |
| RF-25 | Desbloqueo de contenido Premium | ✅ | `projects/permissions.py: can_see_technical` |
| RF-26 | Consulta de roadmap | ✅ | Línea de tiempo (`ProjectStage`) en el detalle |
| RF-27 | Repositorios y demos según permisos del autor | ✅ | `links_visibility` (público / Pro / privado) |
| RF-28 | Contacto directo | ✅ | `messaging:start`, `conversation` |
| RF-29 | Solicitud y agenda de entrevistas | ✅ | `messaging:interview_create`, `interview_reply`, `interviews` |
| RF-30 | Retroalimentación técnica | ✅ | Comentarios con respuestas (`projects:comment`) |
| RF-31 | Publicación de retos | ✅ | `challenges:create` (primer reto gratis, luego Pro) |
| RF-32 | Consulta de retos | ✅ | `challenges:board`, `detail` |
| RF-33 | Postulación individual o en equipo | ✅ | `challenges:apply` |
| RF-34 | Gestión de postulaciones | ✅ | `challenges:applications` (aceptar / no seleccionar con mensaje) |
| RF-35 | Equipos multidisciplinarios con roles | ✅ | `ProjectMember` + `projects:team` |
| RF-36 | Vinculación de integrantes | ✅ | Invitación + aceptación (`projects:invitations`); aparece en el portafolio de cada uno |
| RF-37 | Panel de administración | ✅ | `core:admin_panel` + Django admin (`/admin/`) |
| RF-38 | Reportes y estadísticas | ✅ | `core:admin_panel` (totales, por categoría, universidad y estado) |

## Requerimientos técnicos

| ID | Requerimiento | Estado | Notas |
|---|---|---|---|
| RT-01 | Arquitectura MVT | ✅ | Django |
| RT-02 | Python 3 | ✅ | 3.10+ |
| RT-03 | Django | ✅ | 5.1 |
| RT-04 | API REST | ✅ | DRF en `/api/` (solo lectura) |
| RT-05 | HTML5, CSS3, JavaScript | ✅ | `templates/`, `static/` |
| RT-06 | Bootstrap 5 | ✅ | Incluido localmente en `static/vendor/` |
| RT-07 | PostgreSQL | ✅ | `DB_ENGINE=postgres` en `.env`; SQLite por defecto para desarrollo |
| RT-08 | Google OAuth 2.0 | 🟡 | Simulado con código por correo. Ver "Pasar a OAuth real" abajo |
| RT-09 | Validación de dominio institucional | ✅ | Lista blanca editable en el admin |
| RT-10 | Autenticación de empresas | ✅ | Correo + contraseña |
| RT-11 | JWT | ✅ | `/api/token/` (SimpleJWT) |
| RT-12 | Roles y permisos | ✅ | `core/decorators.py` |
| RT-13 | Revalidación (`verified_at`) | ✅ | 180 días configurable (`REVALIDATION_DAYS`) |
| RT-14 | Almacenamiento multimedia | 🟡 | Local en `media/`. Para S3/Cloudinary basta cambiar el *storage* de Django |
| RT-15 | Pasarela de pagos | 🟡 | Simulada (`Payment` con referencia `SIM-…`) |
| RT-16 | Webhooks de pagos | ⏭️ | Se agregan al integrar Stripe/Mercado Pago; `activate_plan()` ya es la función que llamaría el webhook |
| RT-17 | Validar permisos antes de entregar contenido | ✅ | Plantillas y API usan `projects/permissions.py` |
| RT-18 | Notificaciones | ✅ | Visualizaciones, favoritos, postulaciones, entrevistas, mensajes, equipo, comentarios |
| RT-19 | Validar formato y tamaño de archivos | ✅ | `core/validators.py` (imágenes 5 MB, video 50 MB, PDF 10 MB) |
| RT-20 | Hash de contraseñas | ✅ | PBKDF2 de Django + validadores de contraseña |
| RT-21 | Protección SQLi, XSS, CSRF | ✅ | ORM, auto-escape de plantillas, `{% csrf_token %}`, acciones destructivas por POST, redirecciones `next` validadas |
| RT-22 | HTTPS | ✅ | Con `DEBUG=False` se activan `SECURE_SSL_REDIRECT`, cookies seguras y HSTS |
| RT-23 | Público / privado / Premium | ✅ | `technical_visibility`, `links_visibility`, `is_published` |
| RT-24 | Registro de actividad | ✅ | `ActivityLog` + `core:activity` |
| RT-25 | Diseño responsivo | ✅ | Bootstrap 5 |
| RT-26 | Navegadores modernos | ✅ | Chrome, Firefox, Edge, Safari |
| RT-27 | Hosting compatible | ✅ | Ver `docs/DESPLIEGUE.md` |
| RT-28 | Respaldos | ✅ | Comandos documentados en `docs/DESPLIEGUE.md` |
| RT-29 | Escalabilidad | ✅ | Apps separadas, consultas con `select_related`, paginación |
| RT-30 | Servicios externos | 🟡 | Enlaces a GitHub/GitLab; OAuth y pagos preparados para integrarse |

## Requerimientos de seguridad

| ID | Requerimiento | Estado | Notas |
|---|---|---|---|
| RS-01 | Identidad institucional | ✅ | Dominio + código + revalidación |
| RS-02 | Verificación de empresas | ✅ | Correo + RFC (formato validado) + revisión del admin |
| RS-03 | Propiedad intelectual | ✅ | Ficha técnica y código bloqueados; términos de uso |
| RS-04 | Privacidad de proyectos | ✅ | El estudiante elige quién ve ficha y enlaces; borradores |
| RS-05 | Autorización Premium | ✅ | `premium_required`, `has_premium` |
| RS-06 | Seguridad en pagos | ✅ | No se piden ni guardan datos bancarios |
| RS-07 | Confidencialidad | 🟡 | Términos de uso (`/terminos/`); el NDA se firma fuera de la plataforma |
| RS-08 | Datos personales (LFPDPPP) | 🟡 | Aviso de privacidad borrador (`/privacidad/`), correo y teléfono ocultos. Requiere revisión legal |
| RS-09 | Trazabilidad | ✅ | `ActivityLog` (no editable desde el admin) |
| RS-10 | Consentimiento en proyectos colaborativos | ✅ | El integrante aparece solo al aceptar la invitación |

## Pasar a OAuth real (cuando se confirme el proveedor de la UTEC)

1. `pip install social-auth-app-django` (o `django-allauth`).
2. Registrar la app en Google Cloud Console / Microsoft Entra y obtener *client id* y *secret*.
3. En el *pipeline*, reutilizar `Institution.match_email()` con el claim `hd` (Google) o `tid`/dominio (Microsoft), y crear el `StudentProfile` igual que hoy lo hace `student_code`.
4. Dejar el flujo por código como alternativa para universidades sin Google/Microsoft.
