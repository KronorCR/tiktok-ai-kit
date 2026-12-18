# Backups y Disaster Recovery - TikTok AI Kit

Fase 10.5: Estrategia de backups, restore y recuperación ante desastres.

---

## Qué se respalda

### 1. Base de datos (Turso)

**Contenido:**
- API keys
- Video jobs
- Métricas de providers
- Configuración

**Frecuencia:** Diaria  
**Retención:** 7 días (configurable)

### 2. Archivos (Cloudflare R2)

**Contenido:**
- Videos generados
- Imágenes
- Audios
- Metadata

**Frecuencia:** Semanal (manifest), On-demand (archivos completos)  
**Retención:** 30 días

---

## Scripts de Backup

### Backup de Base de Datos

**Manual:**

```bash
# Backup con timestamp automático
python scripts/backup_database.py

# Backup a ruta específica
python scripts/backup_database.py --output backups/manual.sql

# Conservar solo últimos 14 días
python scripts/backup_database.py --keep 14
```

**Resultado:**
```
Iniciando backup de base de datos...
Destino: backups/backup_20261218_030000.sql
Tablas encontradas: api_keys, video_jobs, metricas_llm
  Respaldando tabla: api_keys
    ✓ 5 filas respaldadas
  Respaldando tabla: video_jobs
    ✓ 150 filas respaldadas
  Respaldando tabla: metricas_llm
    ✓ 2340 filas respaldadas

✓ Backup completado exitosamente
  Archivo: backups/backup_20261218_030000.sql
  Tamaño: 2.45 MB
  Tablas: 3
```

**Automatizado (cron):**

```bash
# Linux/Mac (crontab)
0 2 * * * cd /app && python scripts/backup_database.py

# Windows (Task Scheduler)
# Acción: python.exe
# Argumentos: scripts\backup_database.py
# Inicio en: C:\ProyectoTikTok
# Trigger: Diariamente a las 2:00 AM
```

---

### Backup de Storage (R2)

**Manifest (inventario):**

```bash
# Generar lista de archivos
python scripts/backup_storage.py

# Resultado: backups/r2_manifest_20261218.json
{
  "backup_date": "2026-12-18T03:00:00Z",
  "total_files": 150,
  "total_size_bytes": 1250000000,
  "files": [
    {
      "key": "videos/abc123.mp4",
      "size": 8500000,
      "last_modified": "2026-12-17T22:00:00Z",
      "etag": "d41d8cd98f00b204e9800998ecf8427e"
    }
  ]
}
```

**Descarga completa (opcional):**

```bash
# Descargar todos los archivos (puede tardar)
python scripts/backup_storage.py --download backups/r2_files/

# ADVERTENCIA: 1.2 GB a descargar
# ¿Continuar? (y/N): y
```

**Backup con rclone (recomendado para prod):**

```bash
# Instalar rclone: https://rclone.org/downloads/

# Configurar R2 en rclone.conf
rclone config

# Sync a bucket S3 de backup
rclone sync r2:tiktok-files s3-backup:tiktok-backup --progress

# O a disco local
rclone sync r2:tiktok-files /mnt/backups/r2/ --progress
```

---

## Restore (Restauración)

### Restaurar Base de Datos

**A SQLite local:**

```bash
# Desde backup SQL
sqlite3 data/db/restored.db < backups/backup_20261218_030000.sql

# Verificar
sqlite3 data/db/restored.db "SELECT COUNT(*) FROM api_keys;"
```

**A Turso:**

```bash
# 1. Descargar backup local de Turso primero
turso db shell tiktokia --dump > current_backup.sql

# 2. Aplicar backup a Turso
turso db shell tiktokia < backups/backup_20261218_030000.sql

# NOTA: Esto REEMPLAZA todos los datos actuales
```

**Restauración selectiva:**

```sql
-- Solo restaurar una tabla
-- 1. Extraer tabla del backup
grep -A 1000 "CREATE TABLE api_keys" backups/backup_20261218_030000.sql > api_keys_only.sql

-- 2. Aplicar
turso db shell tiktokia < api_keys_only.sql
```

---

### Restaurar Archivos (R2)

**Desde manifest:**

```python
import json
import boto3

# Leer manifest
with open('backups/r2_manifest_20261218.json') as f:
    manifest = json.load(f)

# Verificar archivos faltantes
s3 = boto3.client('s3', endpoint_url='...')
for file in manifest['files']:
    try:
        s3.head_object(Bucket='tiktok-files', Key=file['key'])
        print(f"✓ {file['key']} existe")
    except:
        print(f"✗ {file['key']} FALTA - necesita restore")
```

**Desde backup local:**

```bash
# Con rclone
rclone sync /mnt/backups/r2/ r2:tiktok-files --progress

# Con AWS CLI (R2 es compatible)
aws s3 sync backups/r2_files/ s3://tiktok-files \
  --endpoint-url https://[account].r2.cloudflarestorage.com
```

**Upload individual:**

```bash
# Con AWS CLI
aws s3 cp local_file.mp4 s3://tiktok-files/videos/abc123.mp4 \
  --endpoint-url https://[account].r2.cloudflarestorage.com
```

---

## Estrategia de Disaster Recovery

### Escenarios

#### 1. Base de datos corrupta

**Síntomas:**
- Error al conectar a Turso
- Queries fallan
- Datos inconsistentes

**Procedimiento:**
1. Detener API (escalar a 0 en Railway)
2. Descargar último backup bueno
3. Crear nueva BD Turso (si es necesario)
4. Restaurar backup
5. Actualizar `TURSO_DATABASE_URL` en Railway
6. Reiniciar API
7. Verificar con `/api/health`

**Tiempo estimado:** 10-15 minutos  
**Pérdida de datos:** Desde último backup (máx 24h)

---

#### 2. Archivos en R2 borrados

**Síntomas:**
- 404 al descargar videos
- Manifest muestra archivos que no existen

**Procedimiento:**
1. Verificar con manifest qué falta
2. Restaurar desde backup local/S3
3. Si no hay backup: regenerar videos (costoso)

**Tiempo estimado:** Variable (depende de cantidad)  
**Pérdida de datos:** Archivos sin backup se pierden

---

#### 3. Railway caído (downtime total)

**Síntomas:**
- API no responde
- Dashboard inaccesible

**Procedimiento:**
1. Verificar status en Railway dashboard
2. Si es outage de Railway: esperar
3. Si es error de deploy: rollback en Railway
4. Si es quota excedida: aumentar plan

**Tiempo estimado:** 5-30 minutos  
**Pérdida de datos:** Ninguna (Turso y R2 son externos)

---

#### 4. Pérdida total (cuenta hackeada/borrada)

**Síntomas:**
- No hay acceso a nada
- Turso, R2 y Railway inaccesibles

**Procedimiento:**
1. Contactar soporte de cada servicio
2. Mientras tanto, levantar stack nuevo:
   ```bash
   # 1. Nueva BD Turso
   turso db create tiktokia-recovery
   turso db shell tiktokia-recovery < backups/backup_latest.sql
   
   # 2. Nuevo bucket R2
   # Crear en Cloudflare dashboard
   # Restaurar archivos desde backup local
   
   # 3. Nuevo deploy Railway
   # Conectar repo de GitHub
   # Configurar variables de entorno
   # Deploy automático
   ```

**Tiempo estimado:** 2-4 horas  
**Pérdida de datos:** Desde último backup externo

---

## Automatización con GitHub Actions

**Workflow para backups diarios:**

```yaml
# .github/workflows/backup.yml
name: Daily Backups

on:
  schedule:
    - cron: '0 2 * * *'  # 2 AM UTC diario
  workflow_dispatch:  # Manual trigger

jobs:
  backup-database:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      
      - name: Install dependencies
        run: pip install libsql-experimental boto3
      
      - name: Run database backup
        env:
          TURSO_DATABASE_URL: ${{ secrets.TURSO_DATABASE_URL }}
          TURSO_AUTH_TOKEN: ${{ secrets.TURSO_AUTH_TOKEN }}
        run: python scripts/backup_database.py
      
      - name: Upload to S3 (long-term storage)
        env:
          AWS_ACCESS_KEY_ID: ${{ secrets.BACKUP_S3_KEY }}
          AWS_SECRET_ACCESS_KEY: ${{ secrets.BACKUP_S3_SECRET }}
        run: |
          aws s3 cp backups/ s3://tiktok-backups/database/ --recursive
      
      - name: Notify on failure
        if: failure()
        run: |
          curl -X POST ${{ secrets.SLACK_WEBHOOK }} \
            -H 'Content-Type: application/json' \
            -d '{"text":"❌ Backup diario FALLÓ"}'
```

---

## Backups en Producción

### Setup inicial

**1. Crear bucket S3 para backups:**

```bash
# AWS S3 (barato para backups)
aws s3 mb s3://tiktok-backups-longterm

# Lifecycle policy (mover a Glacier después de 30 días)
aws s3api put-bucket-lifecycle-configuration \
  --bucket tiktok-backups-longterm \
  --lifecycle-configuration file://glacier-policy.json
```

**2. Configurar GitHub Actions:**

```bash
# Agregar secrets en GitHub
# Settings -> Secrets and variables -> Actions
TURSO_DATABASE_URL
TURSO_AUTH_TOKEN
BACKUP_S3_KEY
BACKUP_S3_SECRET
SLACK_WEBHOOK (opcional)
```

**3. Verificar backups regularmente:**

```bash
# Cada semana, probar restore
python scripts/backup_database.py --output test_backup.sql
sqlite3 test.db < test_backup.sql
sqlite3 test.db "SELECT COUNT(*) FROM api_keys;"
```

---

## Checklist de DR

**Preparación:**
- [ ] Scripts de backup configurados
- [ ] Backups automáticos (cron/Actions)
- [ ] Manifests de R2 generados
- [ ] Backups almacenados off-site (S3)
- [ ] Procedimientos de restore documentados
- [ ] Contactos de soporte guardados

**En caso de desastre:**
- [ ] Evaluar alcance (BD, archivos, todo)
- [ ] Notificar a usuarios (status page)
- [ ] Seguir procedimiento según escenario
- [ ] Restaurar desde último backup
- [ ] Verificar integridad
- [ ] Reiniciar servicios
- [ ] Monitorear logs/errores
- [ ] Postmortem (qué falló, cómo prevenir)

---

## Monitoreo de Backups

### Alerta si backup falla

**Script para verificar:**

```python
# scripts/check_backup_health.py
from pathlib import Path
from datetime import datetime, timedelta, timezone

backups_dir = Path("backups")
latest = max(backups_dir.glob("backup_*.sql"), key=lambda p: p.stat().st_mtime)

age_hours = (datetime.now(timezone.utc).timestamp() - latest.stat().st_mtime) / 3600

if age_hours > 26:  # Más de 26 horas sin backup
    print(f"❌ Último backup tiene {age_hours:.1f} horas")
    # Enviar alerta
    from src.api.monitoring.alerts import alert_critical
    alert_critical("Backup diario NO corrió", {
        "last_backup": latest.name,
        "age_hours": age_hours
    })
else:
    print(f"✓ Último backup OK ({age_hours:.1f}h atrás)")
```

**Cron para verificar:**

```bash
# Cada hora, verificar que backup diario corrió
0 * * * * cd /app && python scripts/check_backup_health.py
```

---

## Costos

### Almacenamiento de backups

| Servicio | Precio | Uso estimado | Costo/mes |
|----------|--------|--------------|-----------|
| S3 Standard | $0.023/GB | 10 GB backups | $0.23 |
| S3 Glacier | $0.004/GB | 100 GB archivos | $0.40 |
| Cloudflare R2 | $0.015/GB | 50 GB videos | $0.75 |
| **Total** | | | **$1.38/mes** |

### Estrategia óptima

- **BD (SQL):** S3 Standard (acceso frecuente)
- **Archivos >30 días:** S3 Glacier (barato)
- **R2:** Mantener solo últimos 90 días

---

## Referencias

- [Turso Backups](https://docs.turso.tech/features/backups)
- [Cloudflare R2 Docs](https://developers.cloudflare.com/r2/)
- [AWS S3 Lifecycle](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lifecycle-mgmt.html)
- [rclone Documentation](https://rclone.org/docs/)
