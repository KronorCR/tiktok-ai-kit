import secrets
import sys
import os

# Variables
os.environ['TURSO_DATABASE_URL'] = 'libsql://tiktokia-tiktokia.aws-us-east-1.turso.io'
os.environ['TURSO_AUTH_TOKEN'] = 'eyJhbGciOiJFZERTQSIsInR5cCI6IkpXVCJ9.eyJhIjoicnciLCJpYXQiOjE3OTc1NjI5NDAsImlkIjoiMDFhMjVjZWEtNzQwMS03NjYzLTgwZWMtY2NlOTZkYzEwMjM5Iiwia2lkIjoiVWplU3gxQUpkRXB4dHVFYjJkcTRlQTQ5bHc5Tno2Y1RiS05lV2w0a0E0TSIsInJpZCI6IjFlZDBjNTU0LTk4MjUtNDRmNi1iYWU1LTg5YjZkYzAxOGE5ZiJ9.IST45skyf9p8E4zjH9oZt5MoBDpw10hSkzG9Yly6iBk8ajYPQbwDE1DGcOZaaoCal1h3LPuthHXBFFxdoDAyBA'

sys.path.insert(0, '.')
from src.db_cloud import _turso_request

# Generar key
key = f"tiktok_{secrets.token_urlsafe(32)}"
name = "Railway Production"

# INSERT directo (sin get_conn para evitar schema)
_turso_request([{
    "sql": "INSERT INTO api_keys (key, name) VALUES (?, ?)",
    "args": [key, name]
}])

print(f"✅ Key: {key}")
print(f"   Name: {name}")
