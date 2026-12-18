# Changelog

Todos los cambios notables en este proyecto se documentan aquí.

El formato está basado en [Keep a Changelog](https://keepachangelog.com/es/1.0.0/),
y este proyecto adhiere a [Semantic Versioning](https://semver.org/lang/es/).

---

## [1.1.0] - 2026-12-17

### ✨ Agregado

**Fase 10: Optimización y Producción**

- **10.1 Performance y Escalabilidad**
  - Rate limiting por IP (300 req/h) y API key (50-200 req/h)
  - Cache en memoria con TTL (24h videos, 5min métricas)
  - Headers `X-RateLimit-*` en todas las respuestas
  - Tests de rate limiting y cache

- **10.2 Monitoreo y Observabilidad**
  - Endpoint admin `/api/admin/health/dashboard`
  - Endpoint admin `/api/admin/logs`
  - Logging estructurado con contexto
  - Métricas de sistema (CPU, RAM, disco)

- **10.3 Seguridad**
  - Validación de input con Pydantic
  - Security headers (CSP, X-Frame-Options, etc.)
  - Sanitización de strings
  - Tests de seguridad

- **10.4 Documentación API**
  - [docs/API_REFERENCE.md](docs/API_REFERENCE.md) - Referencia completa
  - [docs/postman_collection.json](docs/postman_collection.json) - Colección Postman
  - [docs/QUICKSTART.md](docs/QUICKSTART.md) - Guía de inicio rápido

- **10.5 DevOps**
  - GitHub Actions workflow para tests automáticos
  - Linting con flake8, black, isort
  - Coverage con pytest-cov + Codecov
  - Tests de integración para todos los endpoints

- **10.6 Dependencias**
  - `pytest` 8.3.4, `pytest-cov` 6.0.0, `pytest-asyncio` 0.24.0
  - `black` 24.10.0, `isort` 5.13.2, `flake8` 7.1.1
  - `cachetools` 5.5.0

### 🐛 Corregido

- Imports circulares en Railway (`from src.llm` → `from llm`)
- 15 archivos en `src/llm/` y `src/api/` corregidos
- Consistencia en rutas de imports para despliegues en cloud

### 📝 Documentación

- API Reference con 10 endpoints documentados
- Colección Postman lista para importar
- Quickstart de 5 minutos
- Este CHANGELOG.md

---

## [1.0.0] - 2026-12-16

### ✨ Agregado

**Fase 9: API REST en Producción**

- API Flask con 10 endpoints RESTful
- Autenticación con API keys en Turso
- Middleware de autenticación (`require_api_key`)
- Endpoints de videos, métricas, health
- Deploy en Railway con Gunicorn
- README actualizado con URLs de producción
- docs/API.md con especificación completa

**Funcionalidades:**
- `POST /api/videos/generate` - Generar video completo
- `GET /api/videos/{id}` - Consultar video
- `GET /api/videos` - Listar videos
- `GET /api/metrics/overview` - Métricas de uso
- `GET /api/metrics/providers` - Desglose por provider
- `GET /api/health` - Health check
- `GET /api/status` - Estado del sistema

### 🚀 Despliegue

- **Dashboard:** [tiktok-ai-kit-production.up.railway.app](https://tiktok-ai-kit-production.up.railway.app)
- **API REST:** [comfortable-nurturing-production-0bcee443.up.railway.app](https://comfortable-nurturing-production-0bcee443.up.railway.app)

---

## [0.9.0] - 2026-12-15

### ✨ Agregado

**Fase 8: Orquestador LLM Multi-Provider**

- Orquestador con 3 providers gratuitos
- Fallback automático por paso (Historia, Desglose, etc.)
- Rate limiting y validación de respuestas
- Revisor independiente para QA
- Tests unitarios para cada provider
- Documentación completa en docs/ORCHESTRATOR.md

**Providers soportados:**
- Gemini (Google AI Studio) - Gratuito
- DeepSeek - Gratuito
- Cohere - Gratuito
- Fallback: OpenRouter, Groq, Anthropic

### 📝 Documentación

- docs/ORCHESTRATOR.md - Arquitectura del orquestador
- docs/PROVIDERS.md - Guía de configuración de providers
- docs/ARCHITECTURE.md - Visión general del sistema

---

## [0.8.0] - 2026-12-10

### ✨ Agregado

**Fase 7: Almacenamiento en la Nube**

- Integración con Turso (SQLite distribuido)
- Cloudflare R2 para almacenamiento de videos
- Migraciones desde SQLite local
- Fallback a almacenamiento local si no hay configuración cloud

### 🔧 Cambios

- Variables de entorno opcionales para Turso y R2
- README actualizado con instrucciones de configuración cloud
- Guía de migración en docs/DEPLOYMENT.md

---

## [0.7.0] - 2026-12-05

### ✨ Agregado

**Fase 6: Dashboard Streamlit v2**

- Interfaz rediseñada con 8 pasos visuales
- Métricas en tiempo real (providers, tokens, costos)
- Página de historial de videos generados
- Configuración de providers desde UI
- Validación de API keys en tiempo real

---

## [0.6.0] - 2026-11-28

### ✨ Agregado

**Fase 5: Generación de Imágenes**

- Provider OpenAI DALL-E 3
- Provider Stability AI
- Fallback entre providers
- Optimización de prompts para imágenes verticales (9:16)

---

## [0.5.0] - 2026-11-20

### ✨ Agregado

**Fase 4: Text-to-Speech**

- Integración Azure TTS (60+ voces en español)
- Voces personalizadas por región (MX, ES, AR, CO)
- Ajuste de velocidad y pitch
- Cache de audios generados

---

## [0.4.0] - 2026-11-15

### ✨ Agregado

**Fase 3: Compilación de Video**

- Editor de video con MoviePy
- Sincronización de audio y escenas
- Transiciones entre escenas
- Overlays de texto con subtítulos
- Export en formato vertical (1080x1920)

---

## [0.3.0] - 2026-11-10

### ✨ Agregado

**Fase 2: Pipeline de Generación**

- Generación de historias con Gemini
- Desglose en escenas
- Generación de personajes consistentes
- Descripciones de escenarios
- Generación de títulos virales

---

## [0.2.0] - 2026-11-05

### ✨ Agregado

**Fase 1: Estructura Base**

- Proyecto Python con estructura modular
- Sistema de configuración con .env
- Logging estructurado
- Tests unitarios básicos
- README con instrucciones de instalación

---

## [0.1.0] - 2026-11-01

### ✨ Agregado

- Inicialización del proyecto
- Configuración de Git
- Licencia MIT
- .gitignore para Python

---

[1.1.0]: https://github.com/sarab97/ProyectoTikTok/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/sarab97/ProyectoTikTok/compare/v0.9.0...v1.0.0
[0.9.0]: https://github.com/sarab97/ProyectoTikTok/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/sarab97/ProyectoTikTok/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/sarab97/ProyectoTikTok/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/sarab97/ProyectoTikTok/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/sarab97/ProyectoTikTok/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/sarab97/ProyectoTikTok/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/sarab97/ProyectoTikTok/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/sarab97/ProyectoTikTok/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/sarab97/ProyectoTikTok/releases/tag/v0.1.0
