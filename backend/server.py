from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import motor.motor_asyncio
import os
from datetime import datetime, timezone
import uuid
from dotenv import load_dotenv
from contextlib import asynccontextmanager

# Load environment variables
load_dotenv()

# Database configuration
MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DATABASE_NAME = "accessibility_ai"

# LLM Configuration
EMERGENT_LLM_KEY = os.environ.get("EMERGENT_LLM_KEY", "sk-emergent-235B021558f7636829")

# Global database connection
mongodb_client = None
database = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    global mongodb_client, database
    mongodb_client = motor.motor_asyncio.AsyncIOMotorClient(MONGO_URL)
    database = mongodb_client[DATABASE_NAME]
    print(f"Connected to MongoDB: {DATABASE_NAME}")
    
    # Initialize collections and indexes
    await init_database()
    
    yield
    
    # Shutdown
    if mongodb_client:
        mongodb_client.close()
        print("MongoDB connection closed")

app = FastAPI(
    title="Global Accessibility AI System",
    description="AI expert system for worldwide accessibility information",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models
class ChatMessage(BaseModel):
    id: str = None
    session_id: str
    user_message: str
    ai_response: str = ""
    timestamp: datetime = None
    country: Optional[str] = None
    category: Optional[str] = None  # legal, physical, digital, financial
    
    def __init__(self, **data):
        if 'id' not in data or data['id'] is None:
            data['id'] = str(uuid.uuid4())
        if 'timestamp' not in data or data['timestamp'] is None:
            data['timestamp'] = datetime.now(timezone.utc)
        super().__init__(**data)

class ChatRequest(BaseModel):
    message: str
    session_id: str
    country: Optional[str] = None
    language: str = "es"

class AccessibilityInfo(BaseModel):
    id: str = None
    country: str
    category: str  # legal, physical, digital, financial, assistive_tech
    title: str
    content: str
    source_url: Optional[str] = None
    last_updated: datetime = None
    tags: List[str] = []
    
    def __init__(self, **data):
        if 'id' not in data or data['id'] is None:
            data['id'] = str(uuid.uuid4())
        if 'last_updated' not in data or data['last_updated'] is None:
            data['last_updated'] = datetime.now(timezone.utc)
        super().__init__(**data)

class AssistiveTech(BaseModel):
    id: str = None
    name: str
    description: str
    category: str  # mobility, communication, vision, hearing, cognitive, daily_living
    price_range: str  # free, low_cost, medium_cost, high_cost
    availability: str  # global, regional, country_specific
    free_alternatives: List[str] = []
    cost_info: Optional[str] = None
    where_to_get: List[str] = []
    tags: List[str] = []
    countries: List[str] = []  # Countries where available
    
    def __init__(self, **data):
        if 'id' not in data or data['id'] is None:
            data['id'] = str(uuid.uuid4())
        super().__init__(**data)

class Country(BaseModel):
    id: str = None
    name: str
    code: str  # ISO country code
    language: str
    accessibility_score: Optional[float] = None
    last_updated: datetime = None
    
    def __init__(self, **data):
        if 'id' not in data or data['id'] is None:
            data['id'] = str(uuid.uuid4())
        if 'last_updated' not in data or data['last_updated'] is None:
            data['last_updated'] = datetime.now(timezone.utc)
        super().__init__(**data)

# Initialize database with sample data
async def init_database():
    """Initialize database with countries and sample accessibility information"""
    
    # Countries to initialize
    countries_data = [
        {"name": "España", "code": "ES", "language": "es"},
        {"name": "United States", "code": "US", "language": "en"},
        {"name": "Canada", "code": "CA", "language": "en"},
        {"name": "México", "code": "MX", "language": "es"},
        {"name": "Brasil", "code": "BR", "language": "pt"},
        {"name": "Argentina", "code": "AR", "language": "es"},
        {"name": "Chile", "code": "CL", "language": "es"},
        {"name": "Perú", "code": "PE", "language": "es"},
        {"name": "China", "code": "CN", "language": "zh"},
        {"name": "Japan", "code": "JP", "language": "ja"},
        {"name": "Thailand", "code": "TH", "language": "th"},
        {"name": "Australia", "code": "AU", "language": "en"},
        {"name": "Russia", "code": "RU", "language": "ru"},
        {"name": "India", "code": "IN", "language": "en"},
        {"name": "South Korea", "code": "KR", "language": "ko"}
    ]
    
    # Check if countries already exist
    existing_countries = await database.countries.count_documents({})
    if existing_countries == 0:
        for country_data in countries_data:
            country = Country(**country_data)
            await database.countries.insert_one(country.dict())
        print(f"Initialized {len(countries_data)} countries")
    
    # Comprehensive accessibility information for all supported countries
    accessibility_info_data = [
        # SPAIN
        {
            "country": "ES",
            "category": "legal",
            "title": "Ley General de discapacidad",
            "content": "Real Decreto Legislativo 1/2013, de 29 de noviembre, por el que se aprueba el Texto Refundido de la Ley General de derechos de las personas con discapacidad y de su inclusión social. Esta ley establece el régimen de infracciones y sanciones en materia de igualdad de oportunidades, no discriminación y accesibilidad universal de las personas con discapacidad.",
            "tags": ["ley", "derechos", "inclusión", "discriminación"]
        },
        {
            "country": "ES",
            "category": "physical",
            "title": "Código Técnico de la Edificación - Accesibilidad",
            "content": "El CTE establece las condiciones de accesibilidad en los edificios: rampas con pendiente máxima del 10%, puertas de 80cm de ancho mínimo, ascensores accesibles, plazas de aparcamiento reservadas (1 plaza por cada 40 o fracción).",
            "tags": ["edificación", "rampas", "ascensores", "aparcamiento"]
        },
        {
            "country": "ES",
            "category": "digital",
            "title": "Real Decreto 1112/2018 sobre accesibilidad web",
            "content": "Transpone la Directiva europea sobre accesibilidad de sitios web y aplicaciones móviles del sector público. Exige cumplimiento de WCAG 2.1 nivel AA para organismos públicos.",
            "tags": ["web", "WCAG", "digital", "público"]
        },
        {
            "country": "ES",
            "category": "financial",
            "title": "Prestaciones por discapacidad",
            "content": "Pensión no contributiva de invalidez: hasta 6.804,60€ anuales (2023). Complemento de ayuda para cuidados: hasta 525€ mensuales. Deducción fiscal por discapacidad: 3.000€ (grado ≥33%) o 9.000€ (grado ≥65%).",
            "tags": ["pensión", "ayudas", "deducción", "cuidados"]
        },
        
        # UNITED STATES
        {
            "country": "US",
            "category": "legal",
            "title": "Americans with Disabilities Act (ADA)",
            "content": "Ley de 1990 que prohíbe la discriminación por discapacidad. Los estándares ADA 2010 se aplican a edificios nuevos y modificados. Títulos I-V cubren empleo, servicios públicos, acomodaciones públicas, telecomunicaciones y disposiciones diversas.",
            "tags": ["ADA", "discriminación", "empleo", "servicios públicos"]
        },
        {
            "country": "US",
            "category": "digital",
            "title": "Section 508 - Rehabilitation Act",
            "content": "Requiere que toda la tecnología de información federal sea accesible. La actualización de 2017 alinea con WCAG 2.0. Se aplica a sitios web, software, documentos electrónicos y aplicaciones móviles de agencias federales.",
            "tags": ["Section 508", "federal", "WCAG", "tecnología"]
        },
        {
            "country": "US",
            "category": "physical",
            "title": "ADA 2010 Standards for Accessible Design",
            "content": "Rampas: pendiente máxima 1:12 (8.33%). Puertas: ancho mínimo 32 pulgadas. Ascensores obligatorios en edificios de 3+ pisos. Estacionamiento: 1 espacio accesible por cada 25 espacios regulares.",
            "tags": ["diseño", "rampas", "puertas", "estacionamiento"]
        },
        {
            "country": "US",
            "category": "financial",
            "title": "Social Security Disability Benefits",
            "content": "SSDI: beneficios basados en historial laboral. SSI: hasta $914/mes (2023) para personas elegibles. Medicare/Medicaid para servicios médicos. Programas de asistencia tecnológica estatales disponibles.",
            "tags": ["SSDI", "SSI", "Medicare", "asistencia tecnológica"]
        },
        
        # CANADA
        {
            "country": "CA",
            "category": "legal",
            "title": "Accessible Canada Act (ACA)",
            "content": "Ley federal de 2019 que establece estándares de accesibilidad nacional. Cubre organizaciones federales, transporte y comunicaciones. Objetivo: Canadá libre de barreras para 2040.",
            "tags": ["ACA", "federal", "barreras", "2040"]
        },
        {
            "country": "CA",
            "category": "digital",
            "title": "AODA - Accessibility for Ontarians with Disabilities Act",
            "content": "Ley de Ontario de 2005. Requiere WCAG 2.0 AA para sitios web. Meta: Ontario completamente accesible para 2025. Multas hasta CAD $100,000/día por incumplimiento.",
            "tags": ["AODA", "Ontario", "WCAG", "2025"]
        },
        {
            "country": "CA",
            "category": "physical",
            "title": "Canadian Building Codes - Accessibility",
            "content": "Código Nacional de Construcción de Canadá establece requisitos de accesibilidad. Rampas: pendiente máxima 1:12. Puertas: ancho mínimo 800mm. Ascensores requeridos según altura del edificio.",
            "tags": ["construcción", "rampas", "puertas", "códigos"]
        },
        {
            "country": "CA",
            "category": "financial",
            "title": "Canada Disability Benefits",
            "content": "Canada Pension Plan Disability: hasta $1,538.67/mes (2023). Disability Tax Credit: hasta $8,870 (2023). Programas provinciales de asistencia adicional disponibles.",
            "tags": ["CPP", "disability tax credit", "provincial"]
        },
        
        # MEXICO
        {
            "country": "MX",
            "category": "legal",
            "title": "Ley General para la Inclusión de las Personas con Discapacidad",
            "content": "Ley federal que establece derechos de inclusión y accesibilidad universal. Artículo 1 constitucional garantiza derechos. Adaptaciones progresivas obligatorias hasta 2025 y más allá.",
            "tags": ["inclusión", "universal", "constitucional", "progresiva"]
        },
        {
            "country": "MX",
            "category": "physical",
            "title": "Normas Oficiales Mexicanas (NOMs) - Accesibilidad",
            "content": "Regulaciones técnicas nacionales para accesibilidad. Edificios públicos y privados deben cumplir adaptaciones arquitectónicas. Incluye señalización, braille, lengua de señas mexicana.",
            "tags": ["NOMs", "arquitectónica", "señalización", "braille"]
        },
        {
            "country": "MX",
            "category": "digital",
            "title": "Accesibilidad Digital México",
            "content": "Sitios web gubernamentales deben ser accesibles. Implementación gradual de WCAG 2.1. Lengua de señas mexicana obligatoria en comunicaciones oficiales importantes.",
            "tags": ["gobierno", "WCAG", "lengua de señas"]
        },
        {
            "country": "MX",
            "category": "financial",
            "title": "Pensión para Personas con Discapacidad Permanente",
            "content": "Programa federal: $3,100 pesos bimestrales (2023). Aplica a personas 0-64 años con discapacidad permanente. Programas estatales adicionales disponibles.",
            "tags": ["pensión", "federal", "permanente", "bimestral"]
        },
        
        # BRAZIL
        {
            "country": "BR",
            "category": "legal",
            "title": "Lei Brasileira de Inclusão (LBI) 13.146/2015",
            "content": "Ley que garantiza accesibilidad en espacios públicos y privados, información y comunicación. Artículo 63 establece accesibilidad web obligatoria para órganos gubernamentales y empresas.",
            "tags": ["LBI", "inclusão", "web", "governamental"]
        },
        {
            "country": "BR",
            "category": "physical",
            "title": "ABNT NBR 9050 - Norma de Acessibilidade",
            "content": "Norma técnica brasileña (edición 2020) para accesibilidad arquitectónica y urbana. Define condiciones para uso seguro y autónomo de edificios, espacios, mobiliario y equipamiento urbano.",
            "tags": ["NBR 9050", "arquitetônica", "urbana", "mobiliário"]
        },
        {
            "country": "BR",
            "category": "digital",
            "title": "ABNT NBR 17225 - Acessibilidade Digital",
            "content": "Norma técnica para accesibilidad de sitios web y aplicaciones. Basada en WCAG, garantiza que personas con discapacidad puedan usar TICs con igualdad de oportunidades.",
            "tags": ["NBR 17225", "WCAG", "TICs", "igualdad"]
        },
        {
            "country": "BR",
            "category": "financial",
            "title": "Benefício de Prestação Continuada (BPC)",
            "content": "Beneficio de un salario mínimo mensual para personas con discapacidad en situación de pobreza. En 2023: R$ 1.320/mes. No requiere contribución previa al INSS.",
            "tags": ["BPC", "salário mínimo", "pobreza", "INSS"]
        },
        
        # JAPAN
        {
            "country": "JP",
            "category": "legal",
            "title": "Barrier-Free Law - バリアフリー法",
            "content": "Ley que promueve entornos accesibles en edificios, transporte y espacios públicos. Obliga características como entradas sin escalones, ascensores, bloques táctiles y puertas más anchas.",
            "tags": ["barrier-free", "建築", "交通", "触覚ブロック"]
        },
        {
            "country": "JP",
            "category": "digital",
            "title": "JIS X 8341-3 - Web Accessibility Standard",
            "content": "Estándar industrial japonés obligatorio para organizaciones públicas y privadas. Alineado con WCAG 2.0 AA. Multas hasta ¥200,000 por incumplimiento. Actualizado cada 5 años.",
            "tags": ["JIS X 8341", "WCAG", "obligatorio", "¥200,000"]
        },
        {
            "country": "JP",
            "category": "physical",
            "title": "Building Standards Act - Accessibility Requirements",
            "content": "Ley de Estándares de Construcción enmendada en 2025. Edificios nuevos de 2+ pisos requieren características de accesibilidad. Enfoque en seguridad estructural y eficiencia energética.",
            "tags": ["建築基準法", "2025", "構造安全", "省エネ"]
        },
        {
            "country": "JP",
            "category": "financial",
            "title": "Disability Pension System - 障害年金",
            "content": "Sistema de pensiones por discapacidad japonés. Grado 1: ¥993,750/año, Grado 2: ¥795,000/año (2023). Cobertura médica nacional disponible para personas con discapacidad.",
            "tags": ["障害年金", "等級", "国民健康保険"]
        },
        
        # GLOBAL ASSISTIVE TECHNOLOGY INFORMATION
        {
            "country": "GLOBAL",
            "category": "assistive_tech",
            "title": "Ayudas de Movilidad Gratuitas y de Bajo Costo",
            "content": "Bastones: gratuitos en programas gubernamentales y ONG. Sillas de ruedas manuales: préstamos gratuitos disponibles. Programas como MonTECH (préstamos gratuitos), TechOWL (ayuda hasta $400), programas estatales de préstamo de dispositivos. Modificaciones del hogar: barras de apoyo, rampas portátiles.",
            "tags": ["movilidad", "gratuito", "préstamos", "modificaciones hogar"]
        },
        {
            "country": "GLOBAL", 
            "category": "assistive_tech",
            "title": "Tecnología de Comunicación Accesible",
            "content": "Servicios gratuitos: CapTel y CaptionCall (subtítulos telefónicos financiados por gobierno). Aplicaciones móviles gratuitas de texto-a-voz. Tabletas y teléfonos especializados disponibles en programas de préstamo. Dispositivos de comunicación aumentativa (CAC) - préstamos disponibles.",
            "tags": ["comunicación", "subtítulos", "texto-voz", "CAC"]
        },
        {
            "country": "GLOBAL",
            "category": "assistive_tech", 
            "title": "Ayudas Visuales y Auditivas",
            "content": "Lupas gratuitas en programas comunitarios. Software lector de pantalla gratuito: NVDA, ORCA. Audífonos: programas gubernamentales de subsidio. Alertas visuales y vibratorias: dispositivos de bajo costo disponibles. Aplicaciones móviles gratuitas para magnificación y lectura.",
            "tags": ["visual", "auditivo", "lupas", "lectores pantalla", "audífonos"]
        },
        {
            "country": "GLOBAL",
            "category": "assistive_tech",
            "title": "Tecnología para Vida Diaria y Trabajo",
            "content": "Abridores automáticos de puertas. Dispositivos domóticos de bajo costo (interruptores inteligentes). Herramientas de agarre adaptadas. Software de productividad accesible gratuito. Teclados y ratones adaptativos. Programas de financiamiento para equipos de trabajo.",
            "tags": ["vida diaria", "trabajo", "domótica", "herramientas", "financiamiento"]
        }
    ]
    
    # Assistive Technology Database - Comprehensive catalog
    assistive_tech_data = [
        {
            "name": "Bastón Blanco",
            "description": "Bastón de movilidad para personas con discapacidad visual. Ayuda en navegación y detección de obstáculos.",
            "category": "mobility",
            "price_range": "free",
            "availability": "global",
            "free_alternatives": ["Programas gubernamentales", "Organizaciones de ciegos", "ONCE (España)", "NFB (EE.UU.)"],
            "cost_info": "Generalmente gratuito a través de organizaciones especializadas",
            "where_to_get": ["Organizaciones de personas ciegas", "Servicios sociales", "Hospitales", "Centros de rehabilitación"],
            "tags": ["ceguera", "movilidad", "navegación", "gratuito"],
            "countries": ["ES", "US", "CA", "MX", "BR", "AR", "CL", "PE", "CN", "JP", "TH", "AU", "RU", "IN", "KR"]
        },
        {
            "name": "Silla de Ruedas Manual Estándar",
            "description": "Silla de ruedas manual básica para movilidad independiente. Plegable y ligera.",
            "category": "mobility", 
            "price_range": "low_cost",
            "availability": "global",
            "free_alternatives": ["Programas de préstamo estatales", "Cruz Roja", "Fundaciones benéficas", "Reciclaje de equipos médicos"],
            "cost_info": "$100-300 USD nuevas, gratuitas en programas de préstamo",
            "where_to_get": ["Programas gubernamentales", "Organizaciones benéficas", "Suministros médicos", "Programas de préstamo de AT"],
            "tags": ["movilidad", "manual", "independencia", "préstamo"],
            "countries": ["ES", "US", "CA", "MX", "BR", "AR", "CL", "PE", "CN", "JP", "TH", "AU", "RU", "IN", "KR"]
        },
        {
            "name": "NVDA - Lector de Pantalla",
            "description": "Software gratuito de código abierto que lee el contenido de pantalla en voz alta para personas ciegas.",
            "category": "vision",
            "price_range": "free",
            "availability": "global",
            "free_alternatives": ["ORCA (Linux)", "VoiceOver (Mac/iOS gratuito)", "TalkBack (Android gratuito)"],
            "cost_info": "Completamente gratuito, donaciones opcionales",
            "where_to_get": ["nvaccess.org", "Tiendas de aplicaciones", "Centros de tecnología asistiva"],
            "tags": ["ceguera", "software", "gratuito", "código abierto"],
            "countries": ["ES", "US", "CA", "MX", "BR", "AR", "CL", "PE", "CN", "JP", "TH", "AU", "RU", "IN", "KR"]
        },
        {
            "name": "CapTel - Servicio de Subtítulos Telefónicos",
            "description": "Servicio gratuito que proporciona subtítulos en tiempo real durante llamadas telefónicas.",
            "category": "hearing",
            "price_range": "free",
            "availability": "regional",
            "free_alternatives": ["CaptionCall", "InnoCaption", "Hamilton CapTel"],
            "cost_info": "Gratuito, financiado por programas gubernamentales",
            "where_to_get": ["captel.com", "Proveedores de telecomunicaciones", "Servicios para personas sordas"],
            "tags": ["sordera", "teléfono", "subtítulos", "tiempo real"],
            "countries": ["US", "CA"]
        },
        {
            "name": "Dispositivos de Comunicación Aumentativa (CAC)",
            "description": "Tabletas y dispositivos especializados para personas con dificultades del habla. Incluyen símbolos, texto-a-voz.",
            "category": "communication",
            "price_range": "high_cost",
            "availability": "global",
            "free_alternatives": ["Proloquo2Go (apps móviles)", "Programas de préstamo AT", "Fundaciones especializadas"],
            "cost_info": "$1,000-8,000 USD, pero disponibles en préstamo gratuito",
            "where_to_get": ["Programas de tecnología asistiva", "Centros de habla y lenguaje", "Fundaciones", "Seguros médicos"],
            "tags": ["comunicación", "habla", "símbolos", "texto-voz"],
            "countries": ["ES", "US", "CA", "MX", "BR", "AR", "CL", "PE", "CN", "JP", "TH", "AU", "RU", "IN", "KR"]
        },
        {
            "name": "Amplificadores de Sonido Personal",
            "description": "Dispositivos portátiles que amplifican sonidos ambientales para personas con pérdida auditiva leve.",
            "category": "hearing",
            "price_range": "low_cost",
            "availability": "global",
            "free_alternatives": ["Apps de amplificación móvil", "Programas comunitarios de audífonos"],
            "cost_info": "$20-200 USD, apps móviles gratuitas disponibles",
            "where_to_get": ["Farmacias", "Tiendas de electrónicos", "Amazon", "Programas de salud auditiva"],
            "tags": ["audición", "amplificación", "portátil", "bajo costo"],
            "countries": ["ES", "US", "CA", "MX", "BR", "AR", "CL", "PE", "CN", "JP", "TH", "AU", "RU", "IN", "KR"]
        },
        {
            "name": "Barras de Apoyo para Baño",
            "description": "Barras de seguridad instalables en baños para ayudar en transferencias y prevenir caídas.",
            "category": "daily_living",
            "price_range": "low_cost",
            "availability": "global",
            "free_alternatives": ["Programas de modificación del hogar", "Organizaciones de veteranos", "Servicios sociales"],
            "cost_info": "$15-100 USD, instalación gratuita en algunos programas",
            "where_to_get": ["Ferreterías", "Suministros médicos", "Programas gubernamentales", "Organizaciones benéficas"],
            "tags": ["baño", "seguridad", "caídas", "transferencias"],
            "countries": ["ES", "US", "CA", "MX", "BR", "AR", "CL", "PE", "CN", "JP", "TH", "AU", "RU", "IN", "KR"]
        },
        {
            "name": "Teclados de Alto Contraste y Teclas Grandes",
            "description": "Teclados especializados con teclas grandes y alto contraste para personas con discapacidad visual o motriz.",
            "category": "cognitive",
            "price_range": "medium_cost",
            "availability": "global",
            "free_alternatives": ["Software de teclado en pantalla", "Configuraciones de accesibilidad del SO", "Apps móviles"],
            "cost_info": "$50-300 USD, software gratuito como alternativa",
            "where_to_get": ["Tiendas de tecnología asistiva", "Amazon", "Programas de AT", "Centros de rehabilitación"],
            "tags": ["visión", "motor", "teclado", "alto contraste"],
            "countries": ["ES", "US", "CA", "MX", "BR", "AR", "CL", "PE", "CN", "JP", "TH", "AU", "RU", "IN", "KR"]
        }
    ]
    ]
    
    # Check if accessibility info already exists
    existing_info = await database.accessibility_info.count_documents({})
    if existing_info == 0:
        for info_data in accessibility_info_data:
            info = AccessibilityInfo(**info_data)
            await database.accessibility_info.insert_one(info.dict())
        print(f"Initialized {len(accessibility_info_data)} accessibility records for multiple countries")
    
    # Initialize assistive technology database
    existing_tech = await database.assistive_tech.count_documents({})
    if existing_tech == 0:
        for tech_data in assistive_tech_data:
            tech = AssistiveTech(**tech_data)
            await database.assistive_tech.insert_one(tech.dict())
        print(f"Initialized {len(assistive_tech_data)} assistive technology records")

# LLM Integration
async def get_ai_response(user_message: str, session_id: str, country: str = None):
    """Get AI response using emergent integrations"""
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        # Get relevant context from database
        context = await get_accessibility_context(user_message, country)
        
        # Get assistive technology context if relevant
        tech_context = await get_assistive_tech_context(user_message)
        
        # Create system message with accessibility expertise
        system_message = f"""Eres un experto mundial en accesibilidad física, digital, legal y ayudas técnicas. Tu objetivo es ayudar a las personas a entender las leyes, ayudas, requerimientos de accesibilidad y tecnologías asistivas en diferentes países.

CONOCIMIENTO CONTEXTUAL SOBRE LEYES Y NORMATIVAS:
{context}

CONOCIMIENTO SOBRE AYUDAS TÉCNICAS Y TECNOLOGÍAS ASISTIVAS:
{tech_context}

INSTRUCCIONES:
1. Responde siempre en español, sin importar el idioma de la pregunta
2. Proporciona información específica y actualizada sobre accesibilidad
3. Incluye referencias a leyes específicas (ADA, Section 508, AODA, LBI, etc.)
4. PRIORIZA SIEMPRE SOLUCIONES GRATUITAS O DE BAJO COSTO cuando sea posible
5. Para ayudas técnicas, menciona primero las opciones gratuitas, luego las de pago
6. Sugiere dónde obtener dispositivos y ayudas (programas de préstamo, organizaciones)
7. Diferencia entre accesibilidad física, digital, legal y tecnológica
8. Menciona ayudas económicas y programas de financiamiento
9. Proporciona alternativas específicas según el país cuando sea relevante
10. Si preguntan sobre productos específicos, sugiere tanto opciones gratuitas como comerciales

ESPECIALIDADES:
- Leyes de accesibilidad global (ADA, Section 508, AODA, LBI, Barrier-Free Law, etc.)
- Ayudas técnicas para movilidad, comunicación, visión, audición y vida diaria
- Programas de financiamiento y préstamo de equipos
- Modificaciones del hogar y lugar de trabajo
- Tecnología asistiva gratuita y de código abierto

Países que cubres: España, Estados Unidos, Canadá, México, Brasil, Argentina, Chile, Perú, China, Japón, Tailandia, Australia, Rusia, India, Corea del Sur.
"""
        
        # Initialize chat
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=session_id,
            system_message=system_message
        ).with_model("openai", "gpt-4o")
        
        # Send message and get response
        user_msg = UserMessage(text=user_message)
        response = await chat.send_message(user_msg)
        
        return response
        
    except Exception as e:
        print(f"Error getting AI response: {str(e)}")
        return "Lo siento, hay un problema técnico. Por favor, intenta de nuevo en unos momentos."

async def get_accessibility_context(user_message: str, country: str = None):
    """Get relevant accessibility information from database"""
    try:
        # Search for relevant information
        query = {}
        if country:
            query["country"] = country.upper()
        
        # Get accessibility information
        cursor = database.accessibility_info.find(query).limit(5)
        info_list = await cursor.to_list(length=5)
        
        if not info_list:
            return "No se encontró información específica en la base de datos para este país."
        
        context = "INFORMACIÓN DE ACCESIBILIDAD DISPONIBLE:\n\n"
        for info in info_list:
            context += f"País: {info['country']}\n"
            context += f"Categoría: {info['category']}\n"
            context += f"Título: {info['title']}\n"
            context += f"Contenido: {info['content']}\n"
            context += f"Tags: {', '.join(info['tags'])}\n"
            context += "-" * 50 + "\n"
        
        return context
        
    except Exception as e:
        print(f"Error getting context: {str(e)}")
        return "Error al obtener contexto de la base de datos."

async def get_assistive_tech_context(user_message: str):
    """Get relevant assistive technology information from database"""
    try:
        # Keywords that might indicate assistive technology questions
        tech_keywords = [
            "ayuda técnica", "ayuda tecnológica", "dispositivo", "equipo", "herramienta",
            "bastón", "silla de ruedas", "audífono", "lupa", "teclado", "ratón", "software",
            "aplicación", "app", "gratuito", "gratis", "bajo costo", "barato", "préstamo",
            "movilidad", "comunicación", "visión", "audición", "tecnología asistiva",
            "producto", "solución", "alternativa", "precio", "costo", "dónde comprar",
            "dónde conseguir", "cómo obtener", "financiamiento", "subsidio"
        ]
        
        # Check if the message contains assistive technology keywords
        message_lower = user_message.lower()
        has_tech_keywords = any(keyword in message_lower for keyword in tech_keywords)
        
        if not has_tech_keywords:
            return ""
        
        # Get assistive technology information
        cursor = database.assistive_tech.find({}).limit(10)
        tech_list = await cursor.to_list(length=10)
        
        if not tech_list:
            return ""
        
        context = "INFORMACIÓN SOBRE AYUDAS TÉCNICAS Y TECNOLOGÍAS ASISTIVAS:\n\n"
        for tech in tech_list:
            context += f"Nombre: {tech['name']}\n"
            context += f"Descripción: {tech['description']}\n"
            context += f"Categoría: {tech['category']}\n"
            context += f"Rango de precio: {tech['price_range']}\n"
            context += f"Alternativas gratuitas: {', '.join(tech['free_alternatives'])}\n"
            context += f"Información de costo: {tech['cost_info']}\n"
            context += f"Dónde obtener: {', '.join(tech['where_to_get'])}\n"
            context += f"Países disponibles: {', '.join(tech['countries'])}\n"
            context += "-" * 50 + "\n"
        
        return context
        
    except Exception as e:
        print(f"Error getting tech context: {str(e)}")
        return ""

# API Endpoints

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "Global Accessibility AI System"}

@app.get("/api/countries", response_model=List[Country])
async def get_countries():
    """Get all supported countries"""
    try:
        cursor = database.countries.find().sort("name", 1)
        countries = await cursor.to_list(length=None)
        return [Country(**country) for country in countries]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching countries: {str(e)}")

@app.post("/api/chat")
async def chat_endpoint(request: ChatRequest):
    """Main chat endpoint for accessibility queries"""
    try:
        # Get AI response
        ai_response = await get_ai_response(
            request.message, 
            request.session_id, 
            request.country
        )
        
        # Save chat message to database
        chat_message = ChatMessage(
            session_id=request.session_id,
            user_message=request.message,
            ai_response=ai_response,
            country=request.country
        )
        
        await database.chat_messages.insert_one(chat_message.dict())
        
        return {
            "response": ai_response,
            "session_id": request.session_id,
            "timestamp": chat_message.timestamp
        }
        
    except Exception as e:
        print(f"Chat error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing chat: {str(e)}")

@app.get("/api/chat/{session_id}")
async def get_chat_history(session_id: str):
    """Get chat history for a session"""
    try:
        cursor = database.chat_messages.find(
            {"session_id": session_id}
        ).sort("timestamp", 1)
        
        messages = await cursor.to_list(length=None)
        return [ChatMessage(**msg) for msg in messages]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching chat history: {str(e)}")

@app.get("/api/accessibility/{country}")
async def get_accessibility_info(country: str):
    """Get accessibility information for a specific country"""
    try:
        cursor = database.accessibility_info.find(
            {"country": country.upper()}
        ).sort("category", 1)
        
        info_list = await cursor.to_list(length=None)
        return [AccessibilityInfo(**info) for info in info_list]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching accessibility info: {str(e)}")

@app.post("/api/accessibility")
async def add_accessibility_info(info: AccessibilityInfo):
    """Add new accessibility information (admin endpoint)"""
    try:
        await database.accessibility_info.insert_one(info.dict())
        return {"message": "Accessibility information added successfully", "id": info.id}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error adding accessibility info: {str(e)}")

@app.get("/api/assistive-tech")
async def get_assistive_tech(category: Optional[str] = None, price_range: Optional[str] = None):
    """Get assistive technology information with optional filtering"""
    try:
        query = {}
        if category:
            query["category"] = category
        if price_range:
            query["price_range"] = price_range
            
        cursor = database.assistive_tech.find(query).sort("name", 1)
        tech_list = await cursor.to_list(length=None)
        return [AssistiveTech(**tech) for tech in tech_list]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching assistive tech: {str(e)}")

@app.get("/api/assistive-tech/categories")
async def get_assistive_tech_categories():
    """Get available assistive technology categories"""
    try:
        categories = await database.assistive_tech.distinct("category")
        return {"categories": categories}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching categories: {str(e)}")

@app.get("/api/assistive-tech/free")
async def get_free_assistive_tech():
    """Get only free assistive technology options"""
    try:
        cursor = database.assistive_tech.find({"price_range": "free"}).sort("category", 1)
        tech_list = await cursor.to_list(length=None)
        return [AssistiveTech(**tech) for tech in tech_list]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching free assistive tech: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app=app, host="0.0.0.0", port=8001)