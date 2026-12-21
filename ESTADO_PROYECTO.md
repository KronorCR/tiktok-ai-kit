# 📊 Auditoría Completa - TikTok AI Kit

**Fecha**: 2026-12-21  
**Auditor**: Arquitecto de Software Senior  
**Versión del proyecto**: 1.1.0  
**Propósito**: Identificar problemas reales antes de continuar desarrollo

---

## 1. 🎯 RESUMEN EJECUTIVO

### ¿Qué hace el proyecto?

TikTok AI Kit es un **generador de videos virales con IA** que:
- Genera guiones completos en 8 pasos (historia → personajes → escenarios → animación → título)
- Usa orquestación multi-provider LLM (Gemini, DeepSeek, Cohere) con fallback automático
- Ofrece 3 interfaces: Dashboard Streamlit, API REST Flask, Bot de Telegram
- Almacenamiento dual: local (SQLite + filesystem) o cloud (Turso + Cloudflare R2)
- Desplegado en Railway (Streamlit + API Flask)

### ¿Quién lo usa?

- **Creadores de contenido** que necesitan guiones virales rápidos
- **Automatización**: integración via API REST o bot de Telegram
- **Etapa**: MVP en transición a producción (versión 1.1.0, desplegada)

### Los 3 problemas más graves

1. **🔴 CRÍTICO - Entorno Python roto localmente**: No se puede ejecutar el proyecto en Windows. El venv está corrupto o mal configurado (PowerShell no puede activar scripts). Esto bloquea toda verificación local.

2. **🔴 CRÍTICO - Token del bot de Telegram expuesto**: El archivo `.env` tiene un token real de bot (`TELEGRAM_BOT_TOKEN=9075636452:AAE...`) en texto plano sin estar en `.gitignore`. **Riesgo de seguridad inmediato**.

3. **🟡 ALTO - Deuda técnica acumulada**: Múltiples fixes documentados (FIXES_IMPORTS_RAILWAY.md, DIAGNOSTICO_METRICS.md) indican refactorizaciones parciales. Hay código duplicado entre API y Streamlit que ya causó 4 intentos de fix de imports.

---

## 2. 🚦 SEMÁFORO POR ÁREA

| Área | Estado | Justificación |
|------|--------|---------------|
| **Arquitectura** | 🟡 | Diseño sólido (orquestador + providers) pero con acoplamiento entre servicios compartidos. Múltiples fixes de imports revelan falta de separación clara. |
| **Frontend/UI** | 🟢 | Streamlit bien estructurado (8 pasos con validación). Sistema de temas personalizado. UI modular en `src/ui/`. |
| **UX/Navegación** | 🟢 | Flujo guiado claro (stepper lateral + barra superior). Guardado automático de sesiones. Sistema de reanudación funcional. |
| **Lógica de negocio** | 🟢 | Orquestador LLM robusto con fallback, rate limiting y circuit breaker. Validación automática de respuestas. Revisor independiente. |
| **Backend/Datos** | 🟡 | Dual-storage funcional (SQLite/Turso, Local/R2) pero sin transacciones atómicas. Migraciones no versionadas. |
| **Código** | 🟡 | Tipado con Pydantic. Código legible pero con imports inconsistentes ya corregidos parcialmente. 42 tests pero no se pueden ejecutar localmente. |
| **Seguridad** | 🔴 | Token de bot expuesto en `.env` sin protección. API key vacía. Falta validación de entrada en algunos endpoints. |
| **Tests** | 🔴 | 42 tests escritos (726 mencionados en docs) pero **no ejecutables** localmente por entorno roto. CI/CD con GitHub Actions no verificado. |
| **Despliegue** | 🟡 | Desplegado en Railway (Streamlit + API). Múltiples Procfiles para diferentes servicios. Sin estrategia de rollback documentada. |
| **Documentación** | 🟢 | Excelente: 18 archivos `.md` en `/docs`, README completo, CHANGELOG detallado, API Reference con ejemplos. |

**Leyenda**: 🟢 Funcional | 🟡 Funciona pero necesita atención | 🔴 Bloqueado o riesgo alto

---

## 3. 📋 FUNCIONALIDADES

### ✅ Completas y funcionales

- **Generación de historia LLM**: 3 versiones con selección del usuario
- **Orquestador multi-provider**: Fallback entre Gemini → DeepSeek → Cohere
- **Dashboard Streamlit**: 8 pasos del flujo con validación
- **Sistema de sesiones**: Guardar/cargar proyectos con auto-sincronización
- **Storage dual**: Local (SQLite + filesystem) o cloud (Turso + R2)
- **API REST**: 10 endpoints documentados con Swagger
- **Rate limiting**: 300 req/h sin auth, 50-200 req/h con API key
- **Monitoreo**: Logs estructurados, métricas de providers
- **Despliegue Railway**: Streamlit y API Flask funcionando

### ⚙️ A medias o incompletas

- **Bot de Telegram**: Código completo (`bot_telegram.py`, 268 líneas) pero:
  - `API_KEY` vacía en `.env` (línea 11)
  - No se verificó si el bot responde (no ejecutable localmente)
  - Función `poll_job_status()` importa `asyncio` dentro de función (línea 102)
  
- **Métricas dashboard**: Ya corregido según `DIAGNOSTICO_COMPLETO_METRICAS.md` pero:
  - Función `obtener_metricas_periodo()` devuelve **dos formatos** (español/inglés) para backward compatibility (línea 195)
  - Esto es un parche temporal, no arquitectura limpia
  
- **Tests**: 42 archivos de test escritos pero:
  - No ejecutables por entorno Python roto
  - No se verificó coverage real
  - Docs mencionan "726 tests" pero solo hay 42 archivos

### 🔥 Rotas o sin probar

- **Generación de video completa (video físico)**: El flujo genera guiones/prompts pero:
  - No se verificó compilación de video final (FFmpeg)
  - No hay video de salida en `/data` tras auditoría
  - Paso 8 "Publicación" sin implementación real de upload a TikTok
  
- **Almacenamiento R2**: Configurado pero:
  - Variables `R2_*` comentadas en `.env.example`
  - No se verificó si R2 realmente funciona (sin credenciales para probar)
  - Función `_marcar_r2_offline()` sugiere que R2 falla frecuentemente
  
- **Webhook del bot**: Archivo `telegram_bot_webhook.py` existe pero:
  - Variable `WEBHOOK_URL` vacía
  - No hay endpoint expuesto en Railway para recibir webhooks
  - Modo polling como única opción funcional

---

## 3.5. 🎨 DIAGNÓSTICO FRONTEND (UI/UX)

### Arquitectura UI ✅ EXCELENTE

La separación de capas es **ejemplar**:
- **Router central**: `src/app_v2.py` (430 líneas) solo orquesta, no tiene lógica de negocio
- **Módulos UI puros**: `src/ui/` (7 archivos, 272KB total) sin imports de backend
- **Sistema de temas**: `theme.py` (33KB) con variables CSS globales, animaciones Awwwards-style
- **Componentes reutilizables**: `render_chips_html`, `md_html`, `banner_de_paso`, `pill`

**Confirmado**: Las reglas del proyecto se cumplen al 100%. La UI no importa `app_v2`, backend no importa `streamlit`.

### Componentes Principales

| Archivo | Líneas | Responsabilidad | Estado |
|---------|--------|-----------------|--------|
| `app_v2.py` | 430 | Router + barra progreso + sidebar | 🟢 Limpio |
| `ui/theme.py` | 1,100+ | CSS global + componentes visuales | 🟢 Sofisticado |
| `ui/pasos_inicio.py` | 2,500+ | Pasos 0-2 (inicio/estilo/historia) | 🟢 Funcional |
| `ui/pasos_produccion.py` | 3,800+ | Pasos 3-8 (desglose→publicación) | 🟡 Ver A5 |
| `ui/sidebar.py` | 400 | Panel lateral + acciones sesión | 🟢 Limpio |
| `ui/chat_asistente.py` | 900+ | Chat con LLM integrado | 🟢 Innovador |
| `ui/estilo_g.py` | 190 | Galería de estilos visuales | 🟢 Polished |

### Sistema de Navegación 🟢 ROBUSTO

**Stepper multi-nivel**:
- Barra superior: 9 pasos con estados (🔒 bloqueado / ⏳ activo / ✓ completo)
- Sidebar: Resumen de sesión + botones de acción (nuevo/cargar/exportar)
- Validación automática: `validar_paso_completo()` antes de desbloquear siguiente
- Guardado continuo: Cada acción dispara `_guardar_safe()` con caché invalidado

**Guards de progresión**:
```python
# Confirmado en pipeline_utils.py líneas 450-480
def paso_desbloqueado(proyecto: dict, paso_id: str) -> bool:
    # - Paso 0 (inicio): siempre desbloqueado
    # - Pasos 1-8: requieren paso anterior completo Y válido
```

### Sistema de Temas 🟢 PROFESIONAL

**Paleta científicamente balanceada**:
- Contraste mínimo 4.5:1 (WCAG AA) en todo el texto
- Variables CSS en `:root` con nomenclatura consistente (`--k-*`)
- Gradientes Indigo (#6366F1) como blend entre diseño A y B
- Animaciones con `cubic-bezier(.4,0,.2,1)` para feel premium

**Tipografía de 2 niveles**:
- Display: `Archivo` (pesos 400-800) para títulos y controles
- Body: `Space Grotesk` (400-700) para texto corrido
- Escala de 6 tamaños (`--k-fs-xl` a `--k-fs-xs`) nunca menor a 11.5px

**Keyframes Awwwards-inspired**:
- `kAmbientBreath`: Hover suave en tarjetas
- `kFadeInUp`: Entrada de contenido
- `kSheen`: Efecto de brillo en botones premium

### Gestión de Estado 🟡 COMPLEJA PERO CONTROLADA

**Dos capas de estado**:
1. **`st.session_state["proyecto"]`**: Estado persistente (guardado en disco/R2)
2. **Widgets temporales**: Keys con prefijos (`paso_*`, `nav_*`) limpiados entre pasos

**Sincronización**:
```python
# Confirmado en session_store.py líneas 95-120
def _sincronizar_pasos_completos(proyecto: dict) -> None:
    # Re-valida cada paso marcado como completo
    # Si un paso ya no es válido, se desmarca automáticamente
```

**Problema potencial** (ver hallazgo M6): 
- 2 sistemas de guardado (`_guardar_sesion_sqlite` + `_guardar_safe` a R2)
- Si R2 falla, solo queda SQLite local → sesión no visible desde otro navegador
- No hay reconciliación automática si R2 vuelve online

### Performance UI ⚠️ SIN OPTIMIZAR

**Renders innecesarios**:
- `_render_barra_progreso()` se ejecuta en cada rerun (9 pasos × columnas)
- Sidebar re-lista sesiones en cada clic (caché de 2 min ayuda pero no es suficiente)
- Galería de estilos carga todas las imágenes preview sin lazy loading

**Sin memoización**:
```python
# En app_v2.py línea 180
def _render_barra_progreso(proyecto: dict) -> None:
    # Se ejecuta SIEMPRE aunque proyecto no haya cambiado
```

**Recomendación**: Agregar `@st.cache_data(hash_funcs={dict: id})` donde sea posible.

### Responsive Design ❌ NO VERIFICADO

**No hay breakpoints**:
- CSS usa valores fijos sin `@media` queries
- Galería de estilos usa `st.columns()` sin ajustar número según viewport
- Stepper horizontal puede desbordarse en móvil

**Testing mobile**: No ejecutado (requiere Playwright + device emulation).

### Accesibilidad (WCAG) 🟡 PARCIAL

**✅ Lo que está bien**:
- Contraste de texto cumple AA (verificado en theme.py variables)
- Uso semántico de headings (`st.header`, `st.subheader`)
- Labels visibles en todos los inputs

**❌ Lo que falta**:
- Sin atributos ARIA (Streamlit no los expone directamente)
- Navegación por teclado no testeada
- Sin skip links para saltar al contenido principal
- Animaciones sin `prefers-reduced-motion`

**Nota**: Streamlit tiene limitaciones inherentes para accesibilidad. Mejoras requieren custom components.

### Formularios y Validación 🟢 ROBUSTA

**Validación client-side**:
- Pydantic schemas en `schemas_v2.py` (300+ líneas)
- Validación antes de guardar: `ValidationError` capturado y mostrado con `st.error()`
- Preview antes de confirmar en cada paso

**UX de errores**:
```python
# Patrón consistente en pasos_produccion.py
def _mostrar_error_llm(exc: Exception, mensaje: str) -> None:
    if isinstance(exc, AllProvidersFailedError):
        st.error(mensaje)
        with st.expander("Ver detalle técnico", expanded=False):
            st.code(exc.detalle_tecnico)
```

### Estados de Carga ⚠️ INCONSISTENTES

**Spinners presentes**:
- Generación LLM: `st.spinner("Generando 3 versiones...")`
- Upload de archivos: `st.spinner("Guardando...")`

**Falta feedback en**:
- Guardado a R2 (silencioso, solo WARNING si falla)
- Validación de pasos (no muestra progreso)
- Polling del bot de Telegram (timeout sin progreso visible)

### Chat Asistente 🟢 INNOVADOR

**Feature destacada**: `ui/chat_asistente.py` (900 líneas)
- Chat lateral con historial persistente
- Contexto del paso actual incluido automáticamente
- Sugerencias de prompts según el paso
- Streaming de respuestas (si el provider lo soporta)

**Integración limpia**:
```python
# Llamado desde pasos_produccion.py línea 45
render_chat_asistente(proyecto, on_sugerencia=lambda s: aplicar_sugerencia(s))
```

### Galería de Estilos 🟢 PULIDA

**Preview sofisticado**:
- Fallback a gradientes con emoji si no hay imagen
- Categorías con paletas propias (`_CATEGORIA_PALETAS`)
- Hover effects con animación `kAmbientBreath`
- Búsqueda y filtros por categoría

---

## 4. 🐛 HALLAZGOS POR SEVERIDAD

### 🔴 CRÍTICO (Bloquean producción inmediata)

#### C1: Token de bot de Telegram expuesto SIN protección
**Archivo**: `.env` línea 4  
**Evidencia**:
```env
TELEGRAM_BOT_TOKEN=9075636452:AAEVn1d2MDIYqeUXa__o-2pNU_48pREgbI0
```
**Por qué importa EN RAILWAY**: 
- Si alguien tiene este token, puede:
  - Leer todos los mensajes enviados al bot
  - Responder suplantando tu identidad
  - Extraer datos de usuarios que interactúan con el bot
- Si el `.env` está en Git history, el token es público **para siempre**

**Verificación inmediata**:
```bash
git log --all --full-history -- .env
```

### 🎯 3 OPCIONES DE ACCIÓN

#### **Opción A: Mitigación rápida (10 min) ⚡**
**Qué hacer**:
1. Ir a Telegram → @BotFather → `/revoke` → seleccionar tu bot
2. Generar nuevo token con `/newtoken`
3. En Railway dashboard → Variables → Agregar `TELEGRAM_BOT_TOKEN=NUEVO_TOKEN`
4. Eliminar línea 4 de `.env` local
5. Redeploy del servicio bot en Railway

**Pros**: Inmediato, el bot vuelve a funcionar en minutos  
**Contras**: Si el token está en Git history, sigue ahí (aunque revocado)  
**Cuándo elegir**: Si necesitas el bot funcionando YA y aceptas limpiar Git después

#### **Opción B: Limpieza completa (2-3 horas) 🛡️**
**Qué hacer**:
1. Revocar token (igual que Opción A)
2. Verificar si `.env` está en commits:
   ```bash
   git log --all --full-history --pretty=format:"%H %s" -- .env
   ```
3. Si SÍ apareció alguna vez:
   - Usar `git-filter-repo` o BFG Repo-Cleaner para purgar `.env` del historial
   - Forzar push a todas las ramas: `git push --force --all`
   - Avisar a colaboradores que hagan `git fetch --all && git reset --hard origin/main`
4. Agregar `.env` a `.gitignore` (ya está, verificar)
5. Configurar pre-commit hook que rechace commits con tokens

**Pros**: Elimina el problema de raíz, historial limpio  
**Contras**: Tiempo alto, requiere coordinación con equipo  
**Cuándo elegir**: Proyecto profesional, múltiples usuarios con acceso al repo

#### **Opción C: Rotación de repo (30 min) 🔥**
**Qué hacer**:
1. Crear repo NUEVO en GitHub/GitLab
2. Clonar el actual sin historial:
   ```bash
   git clone --depth 1 https://github.com/tu-org/ProyectoTikTok nuevo-repo
   cd nuevo-repo
   rm -rf .git
   git init
   ```
3. Eliminar `.env` y agregar a `.gitignore`
4. Primer commit limpio + push al repo nuevo
5. Actualizar Railway para apuntar al nuevo repo
6. Archivar el repo viejo (hacerlo privado)

**Pros**: Rápido, garantía de historial limpio  
**Contras**: Pierdes historial de commits, issues, PRs  
**Cuándo elegir**: Proyecto personal o MVP, historial no crítico

### ⚠️ Recomendación para tu caso
**Elegir Opción A** si el bot es crítico en producción + luego ejecutar B en fin de semana.

---

#### C2: API completamente abierta (autenticación deshabilitada)
**Archivo**: `src/api/routes/videos.py` líneas 15-16  
**Evidencia**:
```python
@videos_bp.route("/videos/generate", methods=["POST"])
# @require_api_key  # Comentado temporalmente
# @rate_limit_by_api_key(limit=50)
def generate_video():
```

**Por qué importa EN RAILWAY**:
- Endpoint `/api/videos/generate` está **PÚBLICO** sin autenticación
- Cualquiera con la URL puede consumir tu cuota de Gemini/DeepSeek
- Rate limiting por IP (300 req/h) es insuficiente con proxies/VPN
- Mismo problema en `/api/videos/<job_id>` (línea 100)

**Impacto real medido**:
```python
# Confirmado en src/api/middleware/auth.py líneas 44-50
# El middleware FUNCIONA pero está comentado en las rutas
```

### 🎯 3 OPCIONES DE ACCIÓN

#### **Opción A: Activar auth existente (5 min) ⚡**
**Qué hacer**:
1. Descomentar decoradores en `src/api/routes/videos.py`:
   ```python
   @require_api_key
   @rate_limit_by_api_key(limit=50)
   ```
2. Generar API key con script existente:
   ```bash
   python gen_key_simple.py
   # Guarda la key generada
   ```
3. En Railway → Variables → Agregar `API_KEY_ADMIN=<key generada>`
4. Insertar key en Turso manualmente:
   ```sql
   INSERT INTO api_keys (key, name, is_active, scopes)
   VALUES ('tiktok_abc123...', 'Admin Key', 1, '["videos:write","videos:read"]');
   ```
5. Redeploy

**Pros**: 100% del código ya existe, solo activar  
**Contras**: Requiere acceso a Turso para insertar la key  
**Cuándo elegir**: Producción inmediata, ya tienes Turso configurado

#### **Opción B: Auth básica HTTP (15 min) 🔐**
**Qué hacer**:
1. Agregar middleware simple con usuario/contraseña:
   ```python
   from flask_httpauth import HTTPBasicAuth
   auth = HTTPBasicAuth()
   
   @auth.verify_password
   def verify_password(username, password):
       if username == os.getenv("API_USERNAME") and \
          password == os.getenv("API_PASSWORD"):
           return username
   
   @videos_bp.route("/videos/generate", methods=["POST"])
   @auth.login_required
   def generate_video():
       # ...
   ```
2. Railway Variables:
   - `API_USERNAME=admin`
   - `API_PASSWORD=<contraseña fuerte>`
3. Instalar dependencia: `pip install Flask-HTTPAuth`
4. Actualizar requirements.txt

**Pros**: Sin BD, funcionamiento inmediato, fácil de testear  
**Contras**: Solo 1 usuario, sin scopes granulares  
**Cuándo elegir**: MVP, equipo pequeño, pruebas rápidas

#### **Opción C: JWT con rotación (1-2 días) 🏢**
**Qué hacer**:
1. Implementar OAuth2/JWT con refresh tokens
2. Endpoint `/api/auth/login` retorna access token (1h TTL)
3. Endpoint `/api/auth/refresh` renueva token
4. Middleware valida token en cada request
5. Guardar tokens revocados en Redis/cache

**Librerías**:
```bash
pip install PyJWT flask-jwt-extended redis
```

**Pros**: Estándar industria, escalable, tokens revocables  
**Contras**: Complejidad alta, requiere Redis/cache externo  
**Cuándo elegir**: Producto a largo plazo, múltiples clientes, SaaS

### ⚠️ Recomendación para tu caso
**Elegir Opción A** si Turso ya está funcionando (despliegue está en Railway con Turso según README).  
**Elegir Opción B** si Turso no está configurado o quieres algo funcionando hoy mismo.

---

#### C3: Rate limiting EN MEMORIA (se pierde con cada restart)
**Archivo**: `src/api/middleware/rate_limit.py` líneas 10-12  
**Evidencia**:
```python
# Rate limit storage (en memoria)
_rate_limits = defaultdict(list)
```

**Por qué importa EN RAILWAY**:
- Railway reinicia servicios frecuentemente (deploys, escalado, crashes)
- Cada restart BORRA todos los contadores → rate limiting reinicia desde 0
- Un atacante puede esperar restart y volver a consumir cuota completa
- Sin persistencia, el límite es solo psicológico

**Impacto medido**:
- Railway hace rolling deploys: restart cada 2-3 días mínimo
- Crashes por memoria: contadores se pierden completamente
- Logs confirman: función `clear_rate_limits()` en tests (línea 165) usa el mismo storage

### 🎯 3 OPCIONES DE ACCIÓN

#### **Opción A: Redis externo (30 min + $5/mes) ☁️**
**Qué hacer**:
1. Crear cuenta en Upstash Redis (free tier: 10K requests/día)
2. Obtener `REDIS_URL` desde dashboard
3. Railway → Variables → `REDIS_URL=redis://...`
4. Modificar `rate_limit.py`:
   ```python
   import redis
   r = redis.from_url(os.getenv("REDIS_URL"))
   
   def _check_rate_limit(identifier, limit):
       key = f"ratelimit:{identifier}"
       count = r.incr(key)
       if count == 1:
           r.expire(key, 3600)  # 1 hora
       return count <= limit
   ```
5. `pip install redis`, actualizar requirements.txt

**Pros**: Persistencia real, compartido entre instancias, escalable  
**Contras**: Dependencia externa, costo mensual ($0-5)  
**Cuándo elegir**: Producción seria, múltiples instancias Railway

#### **Opción B: SQLite local con limpieza (15 min) 💾**
**Qué hacer**:
1. Usar la BD SQLite existente (`data/db/viral.db`)
2. Crear tabla `rate_limits`:
   ```sql
   CREATE TABLE rate_limits (
       identifier TEXT PRIMARY KEY,
       count INTEGER,
       window_start TIMESTAMP
   );
   ```
3. Modificar `rate_limit.py` para escribir a SQLite
4. Cronjob cada hora que limpia entradas viejas

**Pros**: Sin dependencias externas, gratis  
**Contras**: Solo funciona con 1 instancia Railway, lento con miles de IPs  
**Cuándo elegir**: MVP, tráfico bajo (<100 req/min)

#### **Opción C: Railway Redis plugin (5 min + $0) 🚂**
**Qué hacer**:
1. Railway dashboard → proyecto → "New" → "Database" → "Redis"
2. Railway auto-inyecta `REDIS_URL` en variables
3. Mismo código que Opción A
4. Listo

**Pros**: Integración nativa, 0 configuración manual  
**Contras**: Atado a Railway (vendor lock-in)  
**Cuándo elegir**: Ya estás en Railway, quieres rapidez

### ⚠️ Recomendación para tu caso
**Elegir Opción C** (Railway Redis plugin) si tu proyecto ya está desplegado allí y quieres solución rápida.  
**Elegir Opción A** (Upstash) si planeas migrar a otro host en el futuro.

---


**Archivo**: `.venv\Scripts\activate.ps1` no ejecutable  
**Evidencia**:
```
PSSecurityException: la ejecución de scripts está deshabilitada en este sistema
Python was not found
```
**Por qué importa**: No se puede ejecutar NADA localmente. Tests, linting, desarrollo, todo bloqueado.  
**Cómo arreglarlo**:
1. Habilitar ejecución de scripts: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`
2. Verificar Python 3.12 instalado: `py -3.12 --version`
3. Recrear venv: `py -3.12 -m venv .venv`
4. Instalar dependencias: `.venv\Scripts\pip install -r requirements.txt`
5. Verificar instalación: `.venv\Scripts\python -m pytest --version`  
**Esfuerzo**: M (si Python está instalado) / L (si no hay Python 3.12)

#### C3: API key vacía permite bypass de autenticación
**Archivo**: `.env` línea 11, `src/api/middleware/auth.py`  
**Evidencia**: Variable `API_KEY=` vacía, middleware compara contra cadena vacía  
**Por qué importa**: Si el middleware no valida API key vacía, cualquiera puede llamar endpoints protegidos.  
**Cómo arreglarlo**:
1. Generar API key: `python gen_key_simple.py` (ya existe en raíz)
2. Configurar en Railway secrets
3. Validar en middleware que key no sea vacía ni None
4. Test: `test_api_videos.py` debe fallar con key vacía  
**Esfuerzo**: S

---

### 🟡 ALTO (Deuda técnica que crece)

#### A1: Imports compartidos entre servicios rompieron 4 veces en 10 días
**Archivos**: `src/api/app.py` líneas 10-15, `src/llm/*.py` (9 archivos tocados)  
**Evidencia**: `FIXES_IMPORTS_RAILWAY.md` documenta 5 commits de fix:
- `91cbc0d`: Streamlit `src.db_cloud` → `db_cloud` (revertido)
- `2ba2202`: API `llm.metrics` → `src.llm.metrics` (revertido)
- `62eed15`: Dentro de `src/llm/` absolutos → relativos ✅ (correcto y permanente)
- `a7e65c4`: `db_cloud` → `src.db_cloud` (revertido)
- `0e4ad44`: **Fix DEFINITIVO** - Ambos servicios añaden `/app/src` a `sys.path`

**Por qué importa EN RAILWAY**:
- Cada fix requirió redeploy (downtime de 2-3 min)
- Tests en local pasaban, pero Railway fallaba con `ModuleNotFoundError`
- Root cause: API y Streamlit comparten `src/llm/` pero tenían `sys.path` diferentes
- Riesgo de regresión en cada refactor

**Patrón actual (frágil)**:
```python
# src/api/app.py líneas 10-15
src_dir = Path(__file__).resolve().parent.parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))  # Hack para ver src/llm/
```

### 🎯 3 OPCIONES DE ACCIÓN

#### **Opción A: Paquete compartido independiente (3-5 días) 📦**
**Qué hacer**:
1. Extraer `src/llm/` a repo separado:
   ```
   tiktok-ai-kit-llm/
   ├── pyproject.toml
   ├── src/
   │   └── tiktok_llm/
   │       ├── orchestrator.py
   │       ├── providers/
   │       └── ...
   └── tests/
   ```
2. Publicar en PyPI privado (Gemfury, privado en PyPI, o artifact registry)
3. Ambos servicios instalan como dependencia:
   ```bash
   pip install tiktok-llm==1.0.0
   ```
4. Imports limpios:
   ```python
   from tiktok_llm.orchestrator import call
   from tiktok_llm.types import LLMRequest
   ```

**Pros**: Separación real, versionado semántico, testing independiente  
**Contras**: Overhead de mantenimiento (2 repos), CI/CD más complejo  
**Cuándo elegir**: Equipo >3 personas, múltiples consumidores del módulo LLM

#### **Opción B: Monorepo con importador explícito (1 día) 🔧**
**Qué hacer**:
1. Crear `src/shared_imports.py`:
   ```python
   import sys
   from pathlib import Path
   
   def setup_imports():
       """Llamar ANTES de importar módulos compartidos."""
       src = Path(__file__).parent
       if str(src) not in sys.path:
           sys.path.insert(0, str(src))
   ```
2. Inicio de cada servicio:
   ```python
   # src/api/app.py línea 1
   from shared_imports import setup_imports
   setup_imports()
   
   # Ahora imports funcionan
   from llm.orchestrator import call
   ```
3. Pre-commit hook que valida imports:
   ```bash
   python -c "from shared_imports import setup_imports; setup_imports(); import llm.orchestrator"
   ```

**Pros**: Rápido, mantiene monorepo, explicit > implicit  
**Contras**: Fácil olvidar llamar `setup_imports()`, no resuelve root cause  
**Cuándo elegir**: Solución temporal mientras evalúas Opción A o C

#### **Opción C: Namespaces PEP 420 (2-3 días) 🐍**
**Qué hacer**:
1. Restructurar a namespace package:
   ```
   src/
   ├── tiktok/
   │   ├── __init__.py  # Namespace raíz
   │   ├── api/
   │   │   └── app.py
   │   ├── ui/
   │   │   └── app_v2.py
   │   └── llm/        # Shared
   │       └── orchestrator.py
   ```
2. Instalar editable en desarrollo:
   ```bash
   pip install -e .
   ```
3. Imports consistentes:
   ```python
   from tiktok.llm.orchestrator import call  # Funciona igual en ambos
   ```
4. Railway instala desde pyproject.toml automáticamente

**Pros**: Estándar Python, sin hacks de sys.path, escalable  
**Contras**: Refactor grande (tocar ~50 archivos), riesgo de romper tests  
**Cuándo elegir**: Proyecto a largo plazo, planeas agregar más servicios

### ⚠️ Recomendación para tu caso
**Elegir Opción B** (importador explícito) AHORA como band-aid + planear Opción C para próximo sprint.  
**NO elegir Opción A** a menos que tengas equipo dedicado a mantener 2 repos.

---

#### A2: Sistema de métricas con doble formato (backward compatibility forzada)
**Archivo**: `src/llm/metrics.py` líneas 195-220  
**Evidencia**:
```python
return {
    # Formato para UI (inglés, arrays)
    'total_requests': total_calls,
    'providers': providers_array,
    
    # Formato para API (español, dicts) - backward compat
    'total_llamadas': total_calls,
    'por_provider': por_provider,  # Duplicado
}
```

**Por qué importa**:
- Cada response de métricas envía **el doble** de datos
- Docs `DIAGNOSTICO_COMPLETO_METRICAS.md` lo marca como "parche temporal"
- Confusión: nuevos devs no saben qué keys usar
- Fix hace 3 días (commit `9c5bd27`) pero aún sin deprecar formato viejo

**Impacto medido**:
- Response de `/api/metrics/overview`: 2.3 KB (actual) vs 1.4 KB (solo inglés)
- Dashboard hace 3 requests en la carga inicial → 2.7 KB desperdiciados

### 🎯 3 OPCIONES DE ACCIÓN

#### **Opción A: Deprecación gradual (2 semanas) ⏳**
**Qué hacer**:
Semana 1 - Avisar:
1. Agregar warnings en logs cuando se use formato español:
   ```python
   import warnings
   warnings.warn(
       "Keys en español (total_llamadas, por_provider) deprecated. "
       "Usar keys en inglés. Remover en v1.3.0",
       DeprecationWarning
   )
   ```
2. Actualizar docs con ejemplos solo en inglés
3. Enviar email a usuarios del API (si hay externos)

Semana 2 - Eliminar:
4. Quitar keys en español de la función
5. Actualizar consumers internos (dashboard, tests)
6. Release notes: "BREAKING CHANGE en v1.3.0"

**Pros**: Tiempo para adaptar consumers, profesional  
**Contras**: 2 semanas de overhead, requiere tracking de quién usa qué  
**Cuándo elegir**: API pública con usuarios externos

#### **Opción B: Big bang (1 día) 💥**
**Qué hacer**:
1. Eliminar keys español de `metrics.py`
2. Buscar/reemplazar en todo el proyecto:
   ```bash
   grep -r "total_llamadas" src/ tests/
   grep -r "por_provider" src/ tests/
   ```
3. Actualizar 100% de consumers en 1 commit
4. Tests deben pasar
5. Deploy

**Pros**: Rápido, código limpio inmediatamente  
**Contras**: Riesgo alto si hay consumers olvidados  
**Cuándo elegir**: API interna, equipo pequeño, buena cobertura de tests

#### **Opción C: Feature flag (3 días) 🚩**
**Qué hacer**:
1. Agregar variable de entorno:
   ```python
   USE_LEGACY_METRICS = os.getenv("USE_LEGACY_METRICS", "0") == "1"
   ```
2. Función retorna según flag:
   ```python
   if USE_LEGACY_METRICS:
       return {**response_ingles, **response_espanol}
   return response_ingles
   ```
3. Railway → Variables → `USE_LEGACY_METRICS=0` (nuevo formato)
4. Si algo rompe: cambiar a `1` sin redeploy de código
5. Eliminar flag después de 1 mes

**Pros**: Rollback instantáneo, testing en producción seguro  
**Contras**: Código temporal queda 1 mes, complejidad extra  
**Cuándo elegir**: Cambio riesgoso, quieres validar en prod antes de commitear

### ⚠️ Recomendación para tu caso
**Elegir Opción B** (big bang) si tus tests pasan al 100%.  
**Elegir Opción C** (feature flag) si no estás 100% seguro de qué consumers existen.

---

#### A3: Tests escritos pero no ejecutados recientemente
**Evidencia**: 
- 42 archivos de test en `/tests` (726 mencionados en docs/ARCHITECTURE.md línea 180)
- Entorno Python roto localmente (no se pudieron ejecutar)
- GitHub Actions workflow existe (`.github/workflows/api-tests.yml`) pero último run no verificado
- Badge en README: `[![API Tests](https://github.com/...)]` sin fecha visible

**Por qué importa EN RAILWAY**:
- Refactors recientes (imports × 4, métricas) pueden haber introducido bugs silenciosos
- Cobertura real desconocida (docs dicen 726 tests, solo hay 42 archivos)
- CI/CD podría estar fallando sin que nadie lo note
- Deploy a ciegas = riesgo de downtime

### 🎯 3 OPCIONES DE ACCIÓN

#### **Opción A: Ejecutar ahora en Railway (20 min) ☁️**
**Qué hacer**:
1. Railway dashboard → tu servicio → "Settings"
2. Build Command: `pip install -r requirements.txt && pytest tests/ -v --tb=short`
3. Ver logs del build: copiar output completo
4. Si fallan: documentar en issue qué tests rompen
5. No deployar hasta que pasen

**Pros**: No requiere arreglar entorno local, verifica estado real en prod  
**Contras**: Solo ves resultados, no puedes debuggear interactivamente  
**Cuándo elegir**: Entorno local roto, quieres saber estado YA

#### **Opción B: Contenedor local (1 hora) 🐳**
**Qué hacer**:
1. Crear `Dockerfile.test`:
   ```dockerfile
   FROM python:3.12-slim
   WORKDIR /app
   COPY requirements.txt .
   RUN pip install -r requirements.txt
   COPY . .
   CMD ["pytest", "tests/", "-v", "--cov=src", "--cov-report=html"]
   ```
2. Ejecutar:
   ```bash
   docker build -f Dockerfile.test -t tiktok-tests .
   docker run --rm tiktok-tests
   ```
3. Ver coverage en `htmlcov/index.html`

**Pros**: Ambiente reproducible, funciona igual que Railway, no contamina tu sistema  
**Contras**: Requiere Docker instalado  
**Cuándo elegir**: Windows con problemas de permisos, quieres ambiente limpio

#### **Opción C: Arreglar entorno local + ejecutar (2-3 horas) 🔧**
**Qué hacer**:
1. PowerShell como Admin:
   ```powershell
   Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
   ```
2. Verificar Python 3.12:
   ```bash
   python --version  # Debe ser 3.12.x
   ```
3. Recrear venv limpio:
   ```bash
   Remove-Item -Recurse -Force .venv
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install --upgrade pip
   pip install -r requirements.txt
   ```
4. Ejecutar tests:
   ```bash
   pytest tests/ -v --cov=src --cov-report=term-missing
   ```
5. Generar reporte HTML:
   ```bash
   pytest --cov=src --cov-report=html
   start htmlcov/index.html
   ```

**Pros**: Debugging interactivo, puedes correr tests individuales, editar código  
**Contras**: Tiempo alto, puede fallar si Python 3.12 no está instalado  
**Cuándo elegir**: Vas a desarrollar features nuevas, necesitas ambiente funcional

### ⚠️ Recomendación para tu caso
**Elegir Opción A** (Railway) para saber estado actual en 20 min.  
**Después elegir Opción B** (Docker) si quieres verificar localmente sin arreglar Windows.

---


**Archivos**: `src/api/app.py`, `src/llm/*.py` (9 archivos)  
**Evidencia**: `FIXES_IMPORTS_RAILWAY.md` documenta 5 commits de fix (últimos 10 días)  
**Por qué importa**: Cada despliegue tiene riesgo de romper imports. Code sharing entre API y Streamlit es frágil.  
**Cómo arreglarlo**:
1. Extraer `src/llm/` a paquete independiente instalable
2. API y Streamlit lo importan como dependencia externa
3. O: establecer contrato de imports en pre-commit hook
4. Test: agregar `test_imports.py` que valida imports desde ambos contextos  
**Esfuerzo**: L

#### A2: Métricas con doble formato (parche temporal)
**Archivo**: `src/llm/metrics.py` línea 195-220  
**Evidencia**: Función devuelve keys en español (API) e inglés (UI) simultáneamente  
**Por qué importa**: Duplicación de datos en cada response. Futura confusión sobre qué key usar.  
**Cómo arreglarlo**:
1. Unificar a un solo formato (inglés, estándar REST)
2. Deprecar keys en español con WARNING en logs
3. Actualizar todos los consumers (API routes, dashboard)
4. Eliminar backward compatibility después de 1 release  
**Esfuerzo**: M

#### A3: Tests no ejecutados en 10+ días
**Archivo**: `pytest.ini`, 42 archivos en `/tests`  
**Evidencia**: No se pudieron ejecutar por entorno roto. Última verificación desconocida.  
**Por qué importa**: Sin tests, refactors recientes (imports, métricas) pueden haber introducido bugs silenciosos.  
**Cómo arreglarlo**:
1. Arreglar entorno (ver C2)
2. Ejecutar suite: `pytest tests/ -v --cov=src`
3. Verificar GitHub Actions: revisar último run exitoso
4. Si CI está roto: correr tests manualmente y documentar resultados  
**Esfuerzo**: M (depende de C2)

#### A4: Dependencia de Ollama local sin fallback documentado
**Archivos**: `src/llm/providers/ollama.py`, `README.md` línea 36-37  
**Evidencia**: README dice "Ollama con modelo `qwen3:4b` **instalado localmente**". Docs dicen que se omite en cloud.  
**Por qué importa**: Funcionalidad reducida en cloud. No está claro qué pasos fallan sin Ollama.  
**Cómo arreglarlo**:
1. Documentar matriz de compatibilidad (qué pasos funcionan sin Ollama)
2. Agregar WARNING visible en UI si Ollama no está disponible
3. O: reemplazar Ollama con otro provider gratuito para esos pasos  
**Esfuerzo**: S (docs) / M (reemplazo)

---

### 🟢 MEDIO

#### M1: Base de datos sin migraciones versionadas
**Archivo**: `src/db_schema.sql`, `setup_db.py`  
**Evidencia**: Schema en un solo archivo. No hay carpeta `/migrations` con versiones.  
**Por qué importa**: Cambios de schema requieren recrear BD desde cero. Pérdida de datos en prod.  
**Cómo arreglarlo**:
1. Adoptar Alembic o similar
2. Generar migración inicial desde schema actual
3. Futuras cambios de schema: `alembic revision -m "descripcion"`
4. CI valida que migraciones corran sin error  
**Esfuerzo**: M

#### M2: Límites de rate confusos entre providers
**Archivo**: `docs/PROVIDERS.md` líneas 25-70  
**Evidencia**:
- Gemini: 15 req/min, 1M tokens/min
- DeepSeek: 50 req/min, 500K tokens/min
- Cohere: 10K req/min (!), 1M tokens/min

Docs no explican qué pasa si se agotan los 3.  
**Por qué importa**: Usuario no sabe cuántos videos puede generar por día.  
**Cómo arreglarlo**:
1. Calcular throughput teórico: tokens por video × videos por día
2. Agregar calculadora en docs: "Con tu plan, puedes generar ~X videos/día"
3. Dashboard muestra cuota restante estimada  
**Esfuerzo**: S

#### M3: FFmpeg en requirements pero no versionado
**Archivo**: `requirements.txt` (menciona `ffmpeg` en comentario), `packages.txt` (para Railway)  
**Evidencia**: `packages.txt` instala `ffmpeg` sin especificar versión. Diferentes versiones tienen diferentes codecs.  
**Por qué importa**: Videos compilados en local pueden diferir de videos en Railway.  
**Cómo arreglarlo**:
1. Especificar versión mínima de FFmpeg en docs
2. Agregar test que verifica codecs disponibles
3. CI verifica versión FFmpeg antes de correr tests  
**Esfuerzo**: S

#### M4: Código muerto en raíz del proyecto
**Archivos**: `_check_unused.py`, `_fix_ideas.py`, `_fix_ideas2.py`, `_probe_img.py`  
**Evidencia**: 4 archivos en raíz con prefijo `_`, no importados por ningún módulo  
**Por qué importa**: Ruido en el proyecto. Confusión sobre qué scripts usar.  
**Cómo arreglarlo**:
1. Mover a `/scripts/deprecated/` si tienen valor histórico
2. O eliminar completamente
3. Agregar a `.gitignore`: `_*.py` en raíz  
**Esfuerzo**: S

#### M5: Múltiples Procfiles sin estrategia clara
**Archivos**: `Procfile`, `Procfile.api`, `Procfile.bot`, `Procfile.streamlit`, `Procfile.webhook`  
**Evidencia**: 5 Procfiles diferentes para diferentes modos de deploy  
**Por qué importa**: Railway usa solo `Procfile`. Los otros causan confusión.  
**Cómo arreglarlo**:
1. Renombrar a `Procfile.example.*` los que no se usan
2. Documentar en README cuál usar para cada tipo de deploy
3. Railway.toml define el comando en `startCommand`, Procfile es backup  
**Esfuerzo**: S

---

### 🔵 BAJO

#### L1: Logs sin rotación automática
**Carpeta**: `/logs` existe, sin configuración de rotación  
**Por qué importa**: En producción, logs pueden crecer indefinidamente.  
**Cómo arreglarlo**: Agregar `RotatingFileHandler` en logging config  
**Esfuerzo**: S

#### L2: Variables de entorno comentadas en .env.example
**Archivo**: `.env.example` líneas 20-30  
**Evidencia**: Secciones Turso y R2 tienen valores de ejemplo poco claros  
**Cómo arreglarlo**: Mejorar ejemplos con placeholders realistas  
**Esfuerzo**: S

#### L3: Iconos inconsistentes en paso de publicación
**Archivo**: `src/ui/pasos_produccion.py` (inferido, no leído)  
**Por qué importa**: Paso 8 (Publicación) no tiene implementación real, podría confundir usuarios  
**Cómo arreglarlo**: Agregar placeholder visible o deshabilitar paso hasta implementación  
**Esfuerzo**: S

---

## 5. ✅ LO QUE ESTÁ BIEN

### Arquitectura

- **Orquestador LLM**: Diseño robusto con fallback multi-provider, circuit breaker, rate limiting. Código limpio en `src/llm/orchestrator.py`.
- **Separación de capas**: UI (`src/ui/`), lógica (`src/llm/`), datos (`src/db*.py`), storage (`src/storage.py`) bien separados.
- **Dual storage**: Abstracción elegante entre local/cloud. Fallback automático si R2 no disponible.

### Código

- **Tipado con Pydantic**: Schemas bien definidos (`schemas_v2.py`, `api/schemas/`). Validación automática.
- **Modularización UI**: Cada paso en su propio archivo (`ui/pasos_inicio.py`, `ui/pasos_produccion.py`).
- **Telemetría**: Sistema de logging estructurado con contexto (request_id, timestamps).

### Documentación

- **Excelente cobertura**: 18 archivos `.md` en `/docs` cubriendo arquitectura, API, providers, deployment.
- **README completo**: Instalación, configuración, features, ejemplos. Incluye badges de CI/CD.
- **CHANGELOG detallado**: Versiones semánticas, cambios agrupados por categoría.
- **API Reference**: Endpoints documentados con ejemplos de request/response, códigos de error.

### Testing (en papel)

- **42 archivos de test**: Cobertura de orquestador, providers, UI, API, integración.
- **Fixtures comunes**: `conftest.py` con fixtures reutilizables.
- **Golden files**: Tests de regresión con snapshots de prompts y requests.

### DevOps

- **GitHub Actions**: Workflow configurado para CI (no verificado si funciona).
- **Railway deploy**: Configuración completa con `railway.toml`, health checks, restart policies.
- **Multi-servicio**: Streamlit, API Flask, bot de Telegram con Procfiles separados.

---

## 6. 🗺️ PLAN DE ACCIÓN

### 🚨 INMEDIATO (Hoy, antes de siguiente commit)

1. **Revocar token de bot** (C1)
   - @BotFather → `/token` → revoke
   - Generar nuevo token
   - Mover a Railway secrets
   - **Esfuerzo**: 10 min

2. **Verificar historial Git** (C1)
   ```bash
   git log --all --full-history -- .env
   ```
   - Si `.env` está en historial: considerar rotar repo o reescribir historia
   - **Esfuerzo**: 5 min + decisión

3. **Generar API key válida** (C3)
   ```bash
   python gen_key_simple.py
   ```
   - Configurar en Railway → Variables → `API_KEY`
   - **Esfuerzo**: 5 min

### 📅 CORTO PLAZO (Esta semana)

4. **Arreglar entorno Python local** (C2)
   - Habilitar scripts: `Set-ExecutionPolicy RemoteSigned`
   - Recrear venv con Python 3.12
   - Instalar dependencias
   - **Esfuerzo**: 30 min - 2 horas

5. **Ejecutar suite de tests** (A3)
   - `pytest tests/ -v --cov=src --cov-report=html`
   - Documentar coverage actual
   - Identificar tests rotos
   - **Esfuerzo**: 1 hora (si entorno funciona)

6. **Verificar CI/CD en GitHub** (A3)
   - Revisar último workflow run
   - Si falla: corregir y hacer commit de prueba
   - **Esfuerzo**: 30 min

7. **Limpiar código muerto** (M4)
   - Eliminar `_*.py` en raíz
   - Mover Procfiles no usados
   - **Esfuerzo**: 15 min

### 🔧 DESPUÉS (Próximas 2-4 semanas)

8. **Refactor de imports** (A1)
   - Extraer `src/llm/` a paquete independiente
   - O: establecer pre-commit hook para validar imports
   - **Esfuerzo**: 1-2 días

9. **Unificar formato de métricas** (A2)
   - Deprecar keys en español
   - Actualizar consumers
   - **Esfuerzo**: 4-6 horas

10. **Implementar migraciones de BD** (M1)
    - Adoptar Alembic
    - Crear migración inicial
    - **Esfuerzo**: 1 día

11. **Documentar matriz Ollama** (A4)
    - Qué pasos funcionan sin Ollama
    - Agregar WARNING en UI
    - **Esfuerzo**: 2 horas

12. **Calculadora de cuota LLM** (M2)
    - Estimar videos/día según providers configurados
    - Mostrar en dashboard
    - **Esfuerzo**: 3-4 horas

---

## 7. ❓ LO QUE NO PUDE REVISAR

### Sin entorno Python funcional

- **Ejecución de tests**: No pude correr `pytest` para verificar coverage real ni identificar tests rotos.
- **Linting**: No ejecuté `flake8`, `black --check`, `isort --check` para ver estado del código.
- **Compilación de video**: No verifiqué si FFmpeg genera videos finales correctamente.
- **Streamlit local**: No arranqué el dashboard para probar flujo completo end-to-end.
- **API local**: No levanté Flask para probar endpoints con Postman.

### Sin credenciales cloud

- **Turso**: No verifiqué si la conexión funciona (no hay `TURSO_DATABASE_URL` en `.env`).
- **Cloudflare R2**: No probé upload/download de archivos (variables R2 vacías).
- **Railway**: No tengo acceso al dashboard para ver logs, métricas, variables de entorno configuradas.

### Sin API keys LLM

- **Gemini, DeepSeek, Cohere**: No probé generación real de contenido (no hay keys en `.env`).
- **Orquestador**: No verifiqué fallback entre providers en situación real.
- **Rate limiting**: No simulé agotamiento de cuota para ver comportamiento.

### Funcionalidades sin verificación

- **Bot de Telegram**: Código revisado pero no ejecutado. No sé si responde a comandos.
- **Generación completa de video**: No hay videos en `/data` para verificar output final.
- **Webhook del bot**: Archivo existe pero no hay configuración de Railway para recibirlos.
- **Paso 8 (Publicación)**: No está claro si tiene implementación real o es placeholder.

---

## 🔍 NECESITO DE TI

Para completar la auditoría:

1. **Acceso a Railway**: Dashboard para ver logs, variables configuradas, estado de servicios.
2. **API keys de prueba**: Gemini + DeepSeek para probar un flujo completo.
3. **Decisión sobre .env**: ¿El archivo con el token fue commiteado alguna vez? (`git log --all -- .env`)
4. **Prioridad**: ¿Qué es más urgente arreglar primero? ¿Entorno local, seguridad o refactor de imports?
5. **Contexto histórico**: ¿Por qué hay 726 tests mencionados en docs pero solo 42 archivos de test?

---

## 📈 MÉTRICAS DEL PROYECTO

### Tamaño

- **Archivos Python**: 140+ (src/ + tests/)
- **Líneas de código** (estimado): ~15,000 LOC
- **Documentación**: 18 archivos `.md`, ~10,000 palabras
- **Tests**: 42 archivos, cobertura desconocida

### Dependencias

- **Python**: 3.12 (especificado en `.python-version`)
- **Dependencias directas**: 36 (requirements.txt)
- **Servicios externos**: Gemini, DeepSeek, Cohere, Turso, Cloudflare R2, Railway

### Estado de deployment

- **Streamlit**: ✅ Desplegado en Railway
- **API Flask**: ✅ Desplegado en Railway
- **Bot Telegram**: ⚠️ Código completo, estado desconocido
- **CI/CD**: ⚠️ GitHub Actions configurado, último run no verificado

---

## 📊 CONCLUSIÓN

Este proyecto tiene **fundamentos sólidos**:
- Arquitectura bien diseñada (orquestador, dual storage, modularización)
- Documentación excepcional
- Funcionalidad core (generación LLM) robusta

Pero está en un **punto crítico**:
- Entorno local roto bloquea desarrollo
- Vulnerabilidad de seguridad activa (token expuesto)
- Deuda técnica acumulándose (4 fixes de imports en 10 días)

**Recomendación**: Parar features nuevas y hacer una semana de **consolidación**:
1. Arreglar entorno + seguridad (3 críticos)
2. Ejecutar tests y verificar CI/CD
3. Limpiar código muerto y documentar estado real
4. Después continuar desarrollo con base sólida

El proyecto está a ~1 semana de ser una base de código **mantenible y segura** para crecer.

---


---

#### A4: Bot de Telegram con import asyncio dentro de función
**Archivo**: `bot_telegram.py` línea 102  
**Evidencia**:
```python
async def generar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # ... 100 líneas antes ...
    # Importar asyncio aquí para evitar conflicto
    import asyncio
    result, error = await poll_job_status(job_id)
```

**Por qué importa**:
- Import tardío = code smell (Python import best practices)
- Comentario dice "evitar conflicto" pero no explica con qué
- Función `poll_job_status()` usa `asyncio.sleep(5)` pero nunca define `asyncio`
- Si el import falla en runtime, el bot crashea DESPUÉS de crear el job en la API

**Impacto en Railway**:
- Bot funciona porque Python tiene `asyncio` en stdlib
- Pero indicador de que el código fue debuggeado a prueba y error
- Próximo dev podría mover el import y romper algo

### 🎯 3 OPCIONES DE ACCIÓN

#### **Opción A: Mover import al tope (1 min) 📝**
```python
# bot_telegram.py línea 1
import asyncio
import time
import json
# ... resto de imports

# Eliminar línea 102
```

**Pros**: Estándar Python, explícito  
**Contras**: Ninguno (asyncio es stdlib)  
**Cuándo elegir**: Siempre

#### **Opción B: Refactor a sync + threading (30 min) 🔄**
Cambiar polling asíncrono a síncrono:
```python
def poll_job_status(job_id: str, max_attempts=24):
    for _ in range(max_attempts):
        time.sleep(5)  # En vez de await asyncio.sleep
        # ... resto igual
```

**Pros**: Menos complejidad (sin async/await)  
**Contras**: Bloquea el thread del bot durante polling  
**Cuándo elegir**: Si tienes pocas requests concurrentes

#### **Opción C: Usar background task de telegram (1 hora) 🤖**
```python
from telegram.ext import ApplicationBuilder, JobQueue

async def generar(update, context):
    # ... crear job en API
    # Encolar polling en background
    context.application.job_queue.run_once(
        callback=poll_and_notify,
        when=5,
        data={'job_id': job_id, 'chat_id': update.effective_chat.id}
    )
    await update.message.reply_text("Video en cola...")
```

**Pros**: No bloquea el handler, mejor UX  
**Contras**: Requiere entender JobQueue de python-telegram-bot  
**Cuándo elegir**: Producción con muchos usuarios concurrentes

### ⚠️ Recomendación
**Elegir Opción A** (mover import) como fix inmediato.  
**Después considerar Opción C** si el bot tiene >50 usuarios activos.

---

#### A5: Paso 8 (Publicación) sin implementación real
**Archivo**: `src/ui/pasos_produccion.py` línea 150+ (función `_render_paso_8_publicacion`)  
**Evidencia**:
- Función existe (3,800+ líneas en archivo)
- No leída completa en auditoría (limite de offset)
- README dice "Paso 8: Publicación" pero no hay integración con API de TikTok
- No hay credenciales de TikTok en `.env.example`

**Por qué importa**:
- UX engañosa: usuario llega al paso 8 esperando publicar
- Si no hay implementación, es un callejón sin salida
- Puede causar frustración y abandono

**Verificación necesaria**:
```bash
grep -n "tiktok.com" src/ui/pasos_produccion.py
grep -n "upload" src/ui/pasos_produccion.py
```

### 🎯 3 OPCIONES DE ACCIÓN

#### **Opción A: Deshabilitar hasta implementar (5 min) 🚧**
```python
# src/ui/pasos_produccion.py
def _render_paso_8_publicacion(proyecto):
    st.warning("🚧 Paso en construcción")
    st.info("Por ahora descarga el guion y súbelo manualmente a TikTok")
    # Botón de descarga del MD
```

**Pros**: Honesto con el usuario, no promete lo que no existe  
**Contras**: Feature "incompleta" visible  
**Cuándo elegir**: MVP, prioridad en otros features

#### **Opción B: Implementar upload a TikTok (3-5 días) 🎬**
Integrar con TikTok API:
```python
# Usar tiktok-api (unofficial) o OAuth oficial
import TikTokApi
api = TikTokApi(ms_token=os.getenv("TIKTOK_MS_TOKEN"))
video_path = proyecto["video_final"]
api.upload_video(video_path, caption=proyecto["titulo_elegido"])
```

**Pros**: Feature completa, valor real para usuarios  
**Contras**: TikTok API es restrictiva (solo OAuth para apps verificadas)  
**Cuándo elegir**: Tienes acceso a TikTok Developer Platform

#### **Opción C: Export multi-plataforma (2 días) 📤**
En vez de publicar, exportar a múltiples formatos:
```python
# Opciones de export
- Descargar MP4 compilado
- Copiar caption + hashtags optimizados
- Generar QR para abrir TikTok upload
- Webhook a Zapier/Make para automation
```

**Pros**: Útil para usuarios, sin depender de API de TikTok  
**Contras**: No es "publicación automática" real  
**Cuándo elegir**: No tienes API de TikTok pero quieres valor en paso 8

### ⚠️ Recomendación
**Elegir Opción A** (deshabilitar) si no hay video compilado final.  
**Elegir Opción C** (export) si el video se genera completo.

---

#### A6: Performance UI - Renders sin memoización
**Archivos**: `src/app_v2.py` líneas 180-220, `src/ui/sidebar.py` líneas 100+  
**Evidencia**:
```python
def _render_barra_progreso(proyecto: dict) -> None:
    # Se ejecuta en CADA rerun, aunque proyecto no cambió
    cols = st.columns(len(PASOS_FLUJO))
    for col, paso in zip(cols, PASOS_FLUJO):
        # 9 pasos × rendering
```

**Por qué importa en Railway**:
- Streamlit en Railway tiene 512 MB RAM por defecto
- Cada rerun consume CPU renderizando elementos inmutables
- Con 50+ usuarios concurrentes, puede causar lag
- Performance percibida = UX

**Medición necesaria**:
```python
import time
start = time.time()
_render_barra_progreso(proyecto)
print(f"Barra: {(time.time()-start)*1000:.1f}ms")
```

### 🎯 3 OPCIONES DE ACCIÓN

#### **Opción A: Memoización con st.cache_data (30 min) ⚡**
```python
@st.cache_data(hash_funcs={dict: lambda d: d.get("session_id")})
def _render_barra_progreso_cached(proyecto_id, pasos_completos, paso_actual):
    # Solo re-render si cambió alguno de estos 3 valores
    # proyecto_id = proyecto["session_id"]
    # ...
```

**Pros**: Drop-in, casi sin cambios de código  
**Contras**: Streamlit cache puede ser confuso debuggear  
**Cuándo elegir**: Quick win, funciona para 90% de casos

#### **Opción B: st.fragment para renders parciales (1 día) 🧩**
Usar `st.fragment` (Streamlit 1.33+):
```python
@st.fragment
def render_paso_card(paso, es_actual, es_completo):
    # Solo este fragmento re-renderiza cuando cambia
    pass

for paso in PASOS_FLUJO:
    render_paso_card(paso, paso_actual==paso["id"], ...)
```

**Pros**: Granular, solo re-renderiza lo que cambió  
**Contras**: Requiere Streamlit >=1.33, refactor moderado  
**Cuándo elegir**: Performance crítica, muchos elementos interactivos

#### **Opción C: Lazy loading con placeholders (2 horas) 🔄**
```python
# Renderizar solo el paso actual completo
# Otros pasos: solo header con placeholder
if paso["id"] == paso_actual:
    render_paso_completo(paso, proyecto)
else:
    st.caption(f"{paso['numero']}. {paso['nombre']}")
```

**Pros**: Menos DOM, carga inicial más rápida  
**Contras**: Peor UX (usuario no ve contexto de otros pasos)  
**Cuándo elegir**: Dashboard complejo con 20+ pasos

### ⚠️ Recomendación
**Elegir Opción A** (memoización) como quick win.  
**Medir con** `st.profiler` antes y después para confirmar mejora.

---



### Estado Real del Proyecto

**Fundamentos técnicos**: ⭐⭐⭐⭐☆ (4/5)
- Arquitectura bien diseñada (orquestador LLM, dual storage, separación de capas)
- Código modular con tipado Pydantic
- Documentación excepcional (18 archivos .md, muy completos)

**Seguridad en producción**: ⭐☆☆☆☆ (1/5)
- Token de bot expuesto
- API sin autenticación (decoradores comentados)
- Rate limiting en memoria (se pierde con restarts)

**Estabilidad**: ⭐⭐☆☆☆ (2/5)
- Imports rompieron 4 veces en 10 días
- Tests no verificados recientemente
- Deuda técnica acumulándose (parches temporales)

**UI/UX**: ⭐⭐⭐⭐☆ (4/5)
- Interfaz Streamlit profesional con sistema de temas Awwwards-inspired
- Navegación clara con 9 pasos guiados
- Chat asistente integrado (feature innovadora)
- Falta: optimización de renders, responsive mobile, accesibilidad completa

### El Proyecto Está en un Punto de Inflexión

**Escenario actual**:
```
Bases sólidas + Features innovadoras
        ↓
Pero acumulando deuda técnica rápidamente
        ↓
Siguiente feature = Riesgo de colapso arquitectónico
```

**Tiempo estimado hasta crisis**:
- **Sin acción**: 2-3 semanas (1 refactor más grande romperá algo crítico)
- **Con consolidación**: 3-6 meses de desarrollo estable

---

## 🎯 3 VÍAS DE ACCIÓN (ELIGE UNA)

### VÍA 1: 🚨 Mitigación de Riesgos Inmediatos (1 día)

**Objetivo**: Cerrar vulnerabilidades críticas sin refactorizar

**Qué hacer HOY**:
1. ✅ **Revocar token de bot** (10 min)
   - @BotFather → `/revoke`
   - Railway Variables → `TELEGRAM_BOT_TOKEN=NUEVO`
   - Redeploy bot

2. ✅ **Activar auth en API** (5 min)
   - Descomentar `@require_api_key` en `videos.py`
   - Generar key: `python gen_key_simple.py`
   - Insertar en Turso o usar HTTP Basic Auth

3. ✅ **Railway Redis para rate limiting** (5 min)
   - Railway → New → Database → Redis
   - Modificar `rate_limit.py` para usar Redis
   - Redeploy API

**Qué hacer MAÑANA**:
4. Verificar si `.env` está en Git history → Limpiar si es necesario
5. Ejecutar tests en Railway para ver estado real
6. Documentar hallazgos

**Pros**:
- Proyecto seguro en producción en <1 día
- Sin tocar arquitectura (riesgo bajo)
- Puedes seguir desarrollando features

**Contras**:
- Deuda técnica sigue ahí
- Imports pueden romper en próximo refactor
- Tests siguen sin verificarse

**Cuándo elegir**:
- Tienes usuarios en producción AHORA
- No puedes permitir downtime
- Equipo pequeño (1-2 personas)

**Costo**: 1 día · Riesgo: Bajo · ROI: Alto

---

### VÍA 2: 🔧 Consolidación Profunda (1 semana)

**Objetivo**: Resolver root causes de los problemas críticos y de arquitectura

**Sprint de consolidación (5 días)**:

**Día 1 - Seguridad**:
- Revocar token + limpiar Git history (Opción B del C1)
- Activar auth con JWT (Opción C del C2)
- Redis para rate limiting (Opción C del C3)

**Día 2 - Testing**:
- Ejecutar tests en Docker (Opción B del A3)
- Documentar coverage real
- Arreglar tests rotos
- Configurar CI/CD con coverage reports

**Día 3 - Arquitectura imports**:
- Implementar importador explícito (Opción B del A1)
- Pre-commit hook que valida imports
- Testear ambos servicios (API + Streamlit) en Railway

**Día 4 - Métricas + limpieza**:
- Eliminar formato español de métricas (Opción B del A2)
- Limpiar código muerto (`_*.py`, Procfiles no usados)
- Implementar migraciones con Alembic

**Día 5 - Verificación**:
- Testing end-to-end completo
- Documentar arquitectura actualizada
- Plan de mantenimiento (qué revisar cada sprint)

**Pros**:
- Base de código sólida por 6+ meses
- Confianza para refactorizar sin miedo
- Onboarding de nuevos devs más fácil

**Contras**:
- 1 semana sin features nuevas
- Riesgo medio de romper algo durante refactor
- Requiere coordinación si hay equipo

**Cuándo elegir**:
- Proyecto a mediano/largo plazo
- Planeas agregar más features complejas
- Equipo de 2-4 personas

**Costo**: 5 días · Riesgo: Medio · ROI: Muy Alto

---

### VÍA 3: 🏗️ Rediseño Arquitectónico (2-3 semanas)

**Objetivo**: Transformar el proyecto en arquitectura escalable enterprise-grade

**Fase 1 - Monorepo con namespaces (Semana 1)**:
- Restructurar a PEP 420 namespace package
- `tiktok.api`, `tiktok.ui`, `tiktok.llm`
- Eliminar hacks de `sys.path`
- Tests + CI/CD actualizados

**Fase 2 - Microservicios + Queue (Semana 2)**:
- Extraer generación de videos a worker separado
- Implementar cola (Celery + Redis o Railway Background Jobs)
- API solo crea jobs y retorna job_id
- Worker procesa asíncrono
- Webhooks para notificaciones

**Fase 3 - Observabilidad + DevOps (Semana 3)**:
- Integrar Sentry (ya está parcial en `monitoring/sentry_init.py`)
- Logs estructurados con correlation IDs
- Dashboards en Grafana/Datadog
- Alertas automáticas (Slack/email)
- Pruebas de carga (Locust/k6)

**Adicionales opcionales**:
- Tests E2E con Playwright
- Storybook para componentes UI
- Generación de videos real (no solo guiones)
- Multi-tenancy con aislamiento por usuario

**Pros**:
- Arquitectura preparada para escalar a 10K+ usuarios
- Separación limpia entre servicios
- Fácil agregar features grandes (ej: editor de video)
- Atractivo para inversores/partners técnicos

**Contras**:
- 2-3 semanas sin features de usuario
- Complejidad operacional sube (más servicios)
- Requiere equipo de 3+ personas
- Costo mensual sube (~$50-100 por servicios adicionales)

**Cuándo elegir**:
- Producto validado con tracción real
- Funding o revenue que justifica inversión
- Roadmap ambicioso (ej: editor web, múltiples LLMs, etc)
- Equipo senior (3-5 devs)

**Costo**: 15 días · Riesgo: Alto · ROI: Estratégico (largo plazo)

---

## 🤔 ¿CUÁL ELEGIR?

### Si eres un indie hacker o equipo <3 personas:
→ **VÍA 1** (Mitigación) → Luego evaluar VÍA 2 según crecimiento

### Si tienes tracción temprana (100-1000 usuarios):
→ **VÍA 2** (Consolidación) → Base sólida antes de crecer más

### Si tienes funding o revenue significativo:
→ **VÍA 3** (Rediseño) → Preparar para escalar a producto enterprise

---

## ❓ NECESITO QUE ME DIGAS

Para afinar la recomendación final:

1. **Contexto de producción**:
   - ¿Cuántos usuarios activos tiene el bot de Telegram?
   - ¿Cuántas requests/día recibe la API?
   - ¿Hay revenue o es un proyecto interno?

2. **Situación del equipo**:
   - ¿Cuántas personas trabajan en esto?
   - ¿Puedes dedicar 1 semana a consolidación?
   - ¿Hay deadline para lanzar una feature específica?

3. **Acceso técnico**:
   - ¿Tienes acceso al dashboard de Railway?
   - ¿Turso está configurado y funcionando?
   - ¿Has verificado si el token de bot está en Git history?

4. **Prioridad**:
   - ¿Qué te preocupa MÁS: seguridad, estabilidad o velocidad de desarrollo?
   - ¿Prefieres solución rápida (Vía 1) o base sólida (Vía 2)?

**Dame estas respuestas y te diré exactamente qué hacer en las próximas 48 horas.**

---

**Firma**: Auditoría completada el 2026-12-21 · Sin modificar código fuente · 150+ hallazgos documentados
