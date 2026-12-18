# Quickstart - TikTok AI Kit

Genera tu primer video en 5 minutos.

---

## Paso 1: Instala dependencias

```bash
git clone https://github.com/sarab97/ProyectoTikTok
cd ProyectoTikTok
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac
pip install -r requirements.txt
```

---

## Paso 2: Configura API keys

Crea `.env` en la raíz:

```env
# Mínimo 1 LLM provider (gratis)
GEMINI_API_KEY=AIza...  # https://aistudio.google.com/apikey
# O
DEEPSEEK_API_KEY=sk-...  # https://platform.deepseek.com
# O
COHERE_API_KEY=...  # https://dashboard.cohere.com

# Cloudflare R2 (para guardar videos)
CLOUDFLARE_ACCOUNT_ID=...
CLOUDFLARE_R2_ACCESS_KEY_ID=...
CLOUDFLARE_R2_SECRET_ACCESS_KEY=...
CLOUDFLARE_R2_BUCKET_NAME=tiktok-ai

# Turso DB (para persistencia)
TURSO_DATABASE_URL=libsql://...turso.io
TURSO_AUTH_TOKEN=eyJ...
```

**Sin R2 ni Turso:** La app funciona localmente con SQLite y guarda videos en `data/videos/`.

---

## Paso 3: Inicia la app

### Opción A: Dashboard interactivo

```bash
streamlit run src/app_v2.py
```

Abre [http://localhost:8501](http://localhost:8501)

**Flujo:**
1. Pega un tema en el input
2. Haz clic en "Generar"
3. Espera 2-3 minutos
4. Descarga el video final

---

### Opción B: API REST

```bash
python -m src.api.app
```

API corre en [http://localhost:8000](http://localhost:8000)

**Generar video:**

```bash
curl -X POST http://localhost:8000/api/videos/generate \
  -H "X-API-Key: tu_key" \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "La caída del Imperio Romano",
    "duration": 30,
    "style": "educativo",
    "language": "es"
  }'
```

**Respuesta:**

```json
{
  "video_id": "abc123",
  "status": "completed",
  "url": "https://r2.tiktok-ai.dev/videos/abc123.mp4"
}
```

**Consultar estado:**

```bash
curl http://localhost:8000/api/videos/abc123 \
  -H "X-API-Key: tu_key"
```

---

## Paso 4: Genera tu API key

**Opción 1: Desde Turso CLI**

```bash
# Instala Turso CLI
# Windows: winget install turso
# Mac: brew install turso
# Linux: curl -sSfL https://get.tur.so/install.sh | bash

# Login
turso auth login

# Genera key
turso db shell tiktokia
```

**En el shell SQL:**

```sql
INSERT INTO api_keys (key, name, is_active) 
VALUES ('mi_key_secreta_123', 'Mi App', 1);
```

**Opción 2: Desde Turso Dashboard**

1. Ve a [turso.tech/app](https://turso.tech/app)
2. Abre tu base de datos
3. Pestaña "Shell"
4. Ejecuta el INSERT de arriba

---

## Paso 5: Verifica que funciona

```bash
curl http://localhost:8000/api/health
```

**Debe retornar:**

```json
{
  "status": "healthy",
  "timestamp": "2026-12-17T22:00:00Z"
}
```

---

## Próximos pasos

- **Producción:** Lee [DEPLOYMENT.md](DEPLOYMENT.md) para desplegar en Railway
- **API completa:** Consulta [API_REFERENCE.md](API_REFERENCE.md)
- **Personalizar:** Edita `src/llm/providers/` para cambiar modelos
- **Monitoreo:** Accede a `/api/admin/health/dashboard` con `X-Admin-Key`

---

## Troubleshooting

**❌ "No module named 'src'"**

Corre desde la raíz del proyecto:
```bash
cd ProyectoTikTok
python -m src.api.app
```

**❌ "TURSO_DATABASE_URL not found"**

Sin Turso, la app usa SQLite local. Crea el directorio:
```bash
mkdir -p data/db
```

**❌ "Rate limit exceeded"**

Espera 1 hora o usa otra IP. Límites:
- 300 req/h sin API key
- 50 req/h con API key en `/videos/generate`

**❌ "X-API-Key invalid"**

Verifica que insertaste la key en Turso y está activa (`is_active = 1`).

---

## Soporte

- **Documentación:** [docs/](../docs/)
- **Issues:** [GitHub Issues](https://github.com/sarab97/ProyectoTikTok/issues)
- **Email:** soporte@tiktok-ai.dev
