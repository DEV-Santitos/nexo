"""
Carga datos de demostración para el hackathon.

    python manage.py seed_demo          # crea lo que falte
    python manage.py seed_demo --reset  # borra los datos demo y los vuelve a crear
"""
import io
import random
from datetime import timedelta

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import Career, CompanyProfile, Institution, StudentProfile, User
from challenges.models import Application, Challenge
from messaging.models import Conversation, Message
from notifications.utils import notify
from projects.models import Category, Comment, Project, ProjectMember, ProjectStage, ProjectView, SavedProject
from subscriptions.models import Plan
from subscriptions.utils import activate_plan

PASSWORD_ADMIN = "Admin12345!"
PASSWORD_COMPANY = "Empresa123!"

INSTITUTIONS = [
    ("Universidad Tecnológica de Tulancingo", "UTEC", "utectulancingo.edu.mx"),
    ("Universidad Autónoma del Estado de Hidalgo", "UAEH", "uaeh.edu.mx"),
    ("Universidad Politécnica de Tulancingo", "UPT", "upt.edu.mx"),
    ("Tecnológico Nacional de México", "TecNM", "tecnm.mx"),
    ("Universidad Demo (pruebas)", "DEMO", "demo.edu.mx"),
]
CAREERS = [
    "Tecnologías de la Información e Innovación Digital", "Desarrollo de Software Multiplataforma",
    "Mecatrónica", "Contaduría", "Diseño Digital", "Negocios y Mercadotecnia",
    "Energías Renovables", "Ingeniería Industrial", "Redes y Telecomunicaciones",
]
CATEGORIES = [
    ("Software web", "bi-window"), ("App móvil", "bi-phone"), ("IoT y hardware", "bi-cpu"),
    ("Inteligencia artificial", "bi-robot"), ("Emprendimiento", "bi-rocket-takeoff"),
    ("Sostenibilidad", "bi-tree"), ("Salud", "bi-heart-pulse"), ("Fintech y contabilidad", "bi-calculator"),
    ("Educación", "bi-mortarboard"), ("Videojuegos", "bi-controller"),
]
STUDENTS = [
    ("estudiante@utectulancingo.edu.mx", "Alex Hernández Cruz", "UTEC", 0, 4, "Desarrollador full stack | Python · Django",
     "Python, Django, JavaScript, Bootstrap, PostgreSQL, Git", "Me gusta construir software que resuelva problemas reales de mi región."),
    ("maria.garcia@utectulancingo.edu.mx", "María García López", "UTEC", 1, 5, "Desarrolladora móvil | Kotlin · Compose",
     "Kotlin, Jetpack Compose, Firebase, Figma", "Apasionada del diseño de apps y la experiencia de usuario."),
    ("luis.perez@uaeh.edu.mx", "Luis Pérez Ortega", "UAEH", 2, 7, "Mecatrónica e IoT",
     "Arduino, ESP32, C++, Python, MQTT, SolidWorks", "Hardware, sensores y automatización industrial."),
    ("sofia.ramirez@upt.edu.mx", "Sofía Ramírez Téllez", "UPT", 3, 6, "Contadora y analista de datos",
     "Excel, Power BI, Python, Pandas, SQL", "Uno la contabilidad con la programación para automatizar procesos fiscales."),
]
PROJECTS = [
    {
        "owner": 0, "title": "SADE — Alerta de emergencias para transportistas", "cat": "IoT y hardware", "status": "prototipo",
        "summary": "Dispositivo y app que detectan accidentes o asaltos en camiones de carga y envían alertas con ubicación en tiempo real.",
        "problem": "Los operadores de carga en carreteras de Hidalgo sufren asaltos y accidentes sin forma rápida de pedir ayuda.",
        "objective": "Reducir el tiempo de respuesta ante emergencias enviando la ubicación exacta a contactos y centrales.",
        "justification": "Combina sensores de impacto, un botón de pánico y geolocalización; funciona aun con señal débil enviando SMS.",
        "how": "El ESP32 lee el acelerómetro; si detecta un impacto o se presiona el botón, envía la alerta por GSM y a la API web.",
        "tech": "ESP32, C++, Django, PostgreSQL, Bootstrap, GSM", "colors": ("#4f46e5", "#06b6d4"),
        "arch": "Dispositivo ESP32 → API REST en Django → panel web para centrales de monitoreo. Base de datos PostgreSQL.",
        "metrics": "En pruebas, la alerta llega en menos de 8 segundos. 3 transportistas piloto.",
        "team": [(2, "hardware")], "role": "backend",
    },
    {
        "owner": 1, "title": "Agenda Volley — Gestor de selecciones deportivas", "cat": "App móvil", "status": "desarrollo",
        "summary": "App para que entrenadores y capitanes registren jugadores, asistencias, entrenamientos y partidos de las selecciones universitarias.",
        "problem": "Las selecciones llevan asistencias y convocatorias en libretas y grupos de WhatsApp.",
        "objective": "Centralizar la información del equipo y generar estadísticas por jugador.",
        "justification": "Interfaz pensada para usarse desde la cancha, rápida y sin conexión.",
        "how": "Registro de jugadores, pase de lista con un toque, calendario de torneos y estadísticas.",
        "tech": "Kotlin, Jetpack Compose, Room, Firebase", "colors": ("#f59e0b", "#ef4444"),
        "arch": "MVVM con Room local y sincronización a Firebase.", "metrics": "Usado por 2 selecciones en pruebas.",
        "team": [(0, "backend")], "role": "movil",
    },
    {
        "owner": 3, "title": "ConciliaBot — Conciliación bancaria automática", "cat": "Fintech y contabilidad", "status": "finalizado",
        "summary": "Herramienta que cruza estados de cuenta PDF contra auxiliares contables en Excel y señala diferencias en segundos.",
        "problem": "Los despachos contables concilian a mano cientos de movimientos cada mes.",
        "objective": "Reducir de horas a minutos la conciliación bancaria mensual de pymes.",
        "justification": "Extrae los movimientos del PDF, los normaliza y los empata por fecha e importe con tolerancias.",
        "how": "Subes el estado de cuenta y el auxiliar; el sistema genera un Excel con partidas conciliadas y pendientes.",
        "tech": "Python, Pandas, pdfplumber, Django, Excel", "colors": ("#10b981", "#0ea5e9"),
        "arch": "Módulo de extracción (pdfplumber) → motor de conciliación (Pandas) → reporte Excel.",
        "metrics": "Concilia 600 movimientos en 4 segundos con 98% de coincidencias automáticas.",
        "team": [], "role": "lider",
    },
    {
        "owner": 2, "title": "Invernadero inteligente de bajo costo", "cat": "Sostenibilidad", "status": "prototipo",
        "summary": "Sistema IoT que mide humedad, temperatura y luz para regar automáticamente cultivos de traspatio.",
        "problem": "Los pequeños productores pierden cosechas por riego irregular.",
        "objective": "Automatizar el riego y ahorrar agua.",
        "justification": "Sensores económicos y una válvula controlada por relé; reduce el consumo de agua hasta 30%.",
        "how": "Un ESP32 publica lecturas por MQTT y un tablero web muestra las gráficas y permite regar a distancia.",
        "tech": "ESP32, MQTT, Node-RED, Python", "colors": ("#22c55e", "#84cc16"),
        "arch": "Sensores → ESP32 → broker MQTT → tablero web.", "metrics": "30% menos agua en 2 meses de prueba.",
        "team": [], "role": "lider",
    },
    {
        "owner": 0, "title": "Turnos Clínica — Filas sin papel", "cat": "Salud", "status": "finalizado",
        "summary": "Sistema web de turnos para clínicas con fila general y prioritaria, pantalla de llamado y estadísticas.",
        "problem": "Las salas de espera se saturan y los pacientes prioritarios esperan igual que todos.",
        "objective": "Ordenar la atención con prioridades claras y medir tiempos de espera.",
        "justification": "Dos colas FIFO con reglas de prioridad y una pantalla que llama al siguiente turno.",
        "how": "Recepción genera el turno, el consultorio llama al siguiente y la pantalla lo anuncia.",
        "tech": "Python, web.py, Supabase, Bootstrap", "colors": ("#ec4899", "#8b5cf6"),
        "arch": "Patrón MVC con web.py y base de datos en Supabase.", "metrics": "Tiempo de espera promedio medido por turno.",
        "team": [(3, "documentacion")], "role": "fullstack",
    },
]


def make_cover(title, colors):
    """Genera una portada con degradado usando Pillow."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:  # pragma: no cover
        return None
    w, h = 1200, 675
    c1 = tuple(int(colors[0][i:i + 2], 16) for i in (1, 3, 5))
    c2 = tuple(int(colors[1][i:i + 2], 16) for i in (1, 3, 5))
    img = Image.new("RGB", (w, h))
    draw = ImageDraw.Draw(img)
    for x in range(w):
        t = x / w
        draw.line([(x, 0), (x, h)], fill=tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)))
    for _ in range(14):
        r = random.randint(30, 160)
        cx, cy = random.randint(0, w), random.randint(0, h)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 255, 255), width=2)
    try:
        font = ImageFont.load_default(size=96)
        small = ImageFont.load_default(size=30)
    except TypeError:  # Pillow antiguo
        font = small = ImageFont.load_default()
    # Solo la marca: el título ya se muestra en la tarjeta (y así evitamos problemas con acentos).
    draw.text((70, h // 2 - 40), "nexo.", fill=(255, 255, 255), font=font)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return ContentFile(buf.getvalue())


class Command(BaseCommand):
    help = "Crea datos de demostración (universidades, carreras, planes, usuarios, proyectos y retos)."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Borra los usuarios demo antes de crear")

    @transaction.atomic
    def handle(self, *args, **opts):
        random.seed(8)
        demo_emails = [s[0] for s in STUDENTS] + ["empresa@demo.com", "pro@demo.com", "admin@nexo.local"]
        if opts["reset"]:
            User.objects.filter(email__in=demo_emails).delete()
            self.stdout.write("Datos demo anteriores eliminados.")

        inst = {}
        for name, short, domain in INSTITUTIONS:
            inst[short], _ = Institution.objects.get_or_create(domain=domain, defaults={"name": name, "short_name": short})
        careers = [Career.objects.get_or_create(name=n)[0] for n in CAREERS]
        cats = {n: Category.objects.get_or_create(name=n, defaults={"icon": i})[0] for n, i in CATEGORIES}
        Plan.objects.get_or_create(slug="mensual", defaults={
            "name": "Pro Mensual", "interval": "monthly", "price": 499, "description": "Ideal para un proceso de reclutamiento."})
        Plan.objects.get_or_create(slug="anual", defaults={
            "name": "Pro Anual", "interval": "yearly", "price": 4990, "description": "Para empresas que vinculan todo el año."})

        if User.objects.filter(email="empresa@demo.com").exists():
            self.stdout.write(self.style.WARNING("Los datos demo ya existen. Usa --reset para regenerarlos."))
            return

        # Administrador
        if not User.objects.filter(email="admin@nexo.local").exists():
            User.objects.create_superuser("admin@nexo.local", PASSWORD_ADMIN, first_name="Admin")

        # Estudiantes
        students = []
        now = timezone.now()
        for email, name, short, career_idx, term, headline, skills, bio in STUDENTS:
            u = User.objects.create_user(email, role=User.Role.STUDENT, email_verified=True)
            StudentProfile.objects.create(
                user=u, full_name=name, institution=inst[short], career=careers[career_idx], term=term,
                headline=headline, skills=skills, bio=bio, verified_at=now - timedelta(days=random.randint(1, 60)),
                github_url="https://github.com/", phone="7751234567",
            )
            students.append(u)

        # Empresas
        free_co = User.objects.create_user("empresa@demo.com", PASSWORD_COMPANY, role=User.Role.COMPANY, email_verified=True)
        CompanyProfile.objects.create(
            user=free_co, name="Tecnologías del Valle", kind="empresa", sector="Desarrollo de software", city="Tulancingo, Hgo.",
            website="https://example.com", description="Consultora de software para pymes de la región. Buscamos talento joven para proyectos web y móviles.",
            rfc="TVA200101AB1", verification_status="verified", verified_at=now,
        )
        pro_co = User.objects.create_user("pro@demo.com", PASSWORD_COMPANY, role=User.Role.COMPANY, email_verified=True)
        CompanyProfile.objects.create(
            user=pro_co, name="Grupo Industrial Hidalgo", kind="empresa", sector="Manufactura y logística", city="Pachuca, Hgo.",
            website="https://example.org", description="Empresa de logística con flotilla de 120 unidades. Invertimos en soluciones de IoT y automatización.",
            rfc="GIH150505XY9", verification_status="verified", verified_at=now,
        )
        activate_plan(pro_co, Plan.objects.get(slug="anual"), "Contratación")

        # Proyectos
        created = []
        for data in PROJECTS:
            owner = students[data["owner"]]
            p = Project(
                owner=owner, title=data["title"], category=cats[data["cat"]], status=data["status"], summary=data["summary"],
                problem=data["problem"], objective=data["objective"], justification=data["justification"],
                how_it_works=data["how"], technologies=data["tech"], architecture=data["arch"], impact_metrics=data["metrics"],
                technical_requirements="Python 3.11+, PostgreSQL 15, servidor Linux con 1 GB de RAM.",
                documentation="Manual de usuario y técnico disponibles en el repositorio.",
                repo_url="https://github.com/", demo_url="https://example.com",
            )
            cover = make_cover(data["title"], data["colors"])
            if cover:
                p.cover_image.save(f"demo_{len(created)}.png", cover, save=False)
            p.save()
            ProjectMember.objects.create(project=p, student=owner, role=data["role"], status="accepted")
            for idx, role in data["team"]:
                ProjectMember.objects.create(project=p, student=students[idx], role=role, status="accepted")
            base = timezone.localdate() - timedelta(days=120)
            for i, (kind, title) in enumerate([
                ("ideacion", "Detección del problema y entrevistas"), ("diseno", "Prototipo en Figma y diagrama de base de datos"),
                ("desarrollo", "Primera versión funcional"), ("pruebas", "Pruebas con usuarios reales"),
            ][: 4 if data["status"] != "desarrollo" else 3]):
                ProjectStage.objects.create(project=p, kind=kind, title=title, date=base + timedelta(days=30 * i),
                                            description="Avance documentado con evidencias y decisiones técnicas.")
            created.append(p)

        # Interacciones
        SavedProject.objects.create(company=pro_co, project=created[0])
        ProjectView.objects.create(project=created[0], viewer=pro_co)
        ProjectView.objects.create(project=created[2], viewer=free_co)
        Comment.objects.create(project=created[0], author=pro_co,
                               body="¿Qué autonomía tiene la batería del dispositivo? Nos interesa probarlo en 10 unidades.")
        notify(students[0], "view", "Grupo Industrial Hidalgo vio tu proyecto «SADE».", created[0].get_absolute_url())
        notify(students[0], "save", "Grupo Industrial Hidalgo guardó «SADE» en su lista de seguimiento.", created[0].get_absolute_url())
        conv = Conversation.objects.create(company=pro_co, student=students[0], project=created[0], subject="Interés en «SADE»")
        Message.objects.create(conversation=conv, sender=pro_co, body="¡Hola Alex! Nos gustó mucho SADE. ¿Podemos agendar una llamada esta semana?")

        # Retos (solo de la empresa Pro; la empresa gratuita conserva su reto gratis para la demo)
        deadline = timezone.localdate() + timedelta(days=30)
        c1 = Challenge.objects.create(
            company=pro_co, title="Rastreo de flotilla en tiempo real", modality="estadia", team_size=3, deadline=deadline,
            description="Necesitamos un tablero web que muestre la ubicación de nuestras 120 unidades y alerte desvíos de ruta.",
            objectives="Prototipo funcional con mapa, historial de rutas y alertas por geocerca.",
            skills_required="Python, Django, JavaScript, Mapas, PostgreSQL",
        )
        Challenge.objects.create(
            company=pro_co, title="Sistema de inventario para almacén", modality="integradora", team_size=4, deadline=deadline + timedelta(days=15),
            description="Control de entradas y salidas de refacciones con lectura de códigos de barras desde el celular.",
            objectives="App web responsiva con reportes de existencias y alertas de stock mínimo.",
            skills_required="Django, Bootstrap, SQL, JavaScript",
        )
        app = Application.objects.create(challenge=c1, student=students[0],
                                          proposal="Proponemos usar SADE como base: ya tenemos la parte de geolocalización y la API.",
                                          related_project=created[0])
        app.team.set([students[2]])

        self.stdout.write(self.style.SUCCESS("¡Datos demo creados!"))
        self.stdout.write("  Estudiante: estudiante@utectulancingo.edu.mx (código en /correo-simulado/)")
        self.stdout.write(f"  Empresa gratis: empresa@demo.com / {PASSWORD_COMPANY}")
        self.stdout.write(f"  Empresa Pro:    pro@demo.com / {PASSWORD_COMPANY}")
        self.stdout.write(f"  Admin:          admin@nexo.local / {PASSWORD_ADMIN}")
