"""
Script para inicializar tablas de métricas en SQLite local.
"""
import sys
sys.path.insert(0, 'src')

from db_cloud import get_conn

print("🔧 Inicializando base de datos de métricas...")

db = get_conn()

# Crear tablas de métricas
print("📊 Creando tabla provider_metrics...")
db.execute("""
    CREATE TABLE IF NOT EXISTS provider_metrics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        step_name TEXT NOT NULL,
        provider TEXT NOT NULL,
        model TEXT,
        tokens_in INTEGER,
        tokens_out INTEGER,
        latency_ms INTEGER,
        success INTEGER,
        error_type TEXT,
        proyecto_id TEXT,
        session_id TEXT
    )
""")

db.execute("CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON provider_metrics(timestamp)")
db.execute("CREATE INDEX IF NOT EXISTS idx_metrics_provider ON provider_metrics(provider)")
db.execute("CREATE INDEX IF NOT EXISTS idx_metrics_step ON provider_metrics(step_name)")
db.execute("CREATE INDEX IF NOT EXISTS idx_metrics_success ON provider_metrics(success)")

print("⚖️  Creando tabla ab_tests...")
db.execute("""
    CREATE TABLE IF NOT EXISTS ab_tests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT NOT NULL,
        test_name TEXT NOT NULL,
        step_name TEXT NOT NULL,
        chain_a TEXT,
        chain_b TEXT,
        prompt_hash TEXT,
        num_runs INTEGER DEFAULT 5,
        winner TEXT,
        metrics_a TEXT,
        metrics_b TEXT,
        completed INTEGER DEFAULT 0
    )
""")

db.execute("CREATE INDEX IF NOT EXISTS idx_ab_step ON ab_tests(step_name)")

print("💡 Creando tabla suggestion_rules...")
db.execute("""
    CREATE TABLE IF NOT EXISTS suggestion_rules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT NOT NULL,
        rule_type TEXT NOT NULL,
        condition TEXT NOT NULL,
        action TEXT NOT NULL,
        confidence REAL,
        times_applied INTEGER DEFAULT 0,
        times_correct INTEGER DEFAULT 0,
        enabled INTEGER DEFAULT 1,
        source TEXT
    )
""")

db.execute("CREATE INDEX IF NOT EXISTS idx_rules_enabled ON suggestion_rules(enabled)")
db.execute("CREATE INDEX IF NOT EXISTS idx_rules_confidence ON suggestion_rules(confidence)")

print("✨ Creando tabla llm_suggestions...")
db.execute("""
    CREATE TABLE IF NOT EXISTS llm_suggestions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT NOT NULL,
        trigger_reason TEXT,
        metrics_snapshot TEXT,
        suggestions TEXT,
        applied INTEGER DEFAULT 0
    )
""")

db.execute("CREATE INDEX IF NOT EXISTS idx_llm_suggestions_date ON llm_suggestions(created_at)")

print("👍 Creando tabla suggestion_feedback...")
db.execute("""
    CREATE TABLE IF NOT EXISTS suggestion_feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        suggestion_id INTEGER,
        rule_id INTEGER,
        user_action TEXT,
        result_metrics TEXT,
        created_at TEXT NOT NULL
    )
""")

db.execute("CREATE INDEX IF NOT EXISTS idx_feedback_rule ON suggestion_feedback(rule_id)")

db.commit()

print("\n✅ Base de datos inicializada correctamente")
print(f"📁 Ubicación: {db.execute('PRAGMA database_list').fetchone()[2]}")

# Verificar tablas creadas
tables = db.execute("""
    SELECT name FROM sqlite_master 
    WHERE type='table' AND name LIKE '%metric%' OR name LIKE '%test%' OR name LIKE '%suggest%'
    ORDER BY name
""").fetchall()

print(f"\n📋 Tablas creadas ({len(tables)}):")
for t in tables:
    print(f"   - {t[0]}")
