# Runbook — Forge API

<!-- Generated: 2026-08-11 21:00:00 UTC -->

Guía operativa para ejecutar, monitorizar y resolver incidentes comunes.

---

## Arranque local

```bash
source .venv/bin/activate
cp .env.example .env   # primera vez
forge-api
```

Verificar:

```bash
curl -s http://127.0.0.1:8000/health | jq
```

Respuesta esperada: `"status": "ok"`.

---

## Arranque con Docker

```bash
docker compose up --build -d
docker compose ps
docker compose logs -f api
```

Parar:

```bash
docker compose down
```

Eliminar datos:

```bash
docker compose down -v
```

---

## Variables críticas

| Variable | Default | Acción si incorrecta |
|----------|---------|----------------------|
| `SECRET_KEY` | (requerida) | App no arranca o tokens inválidos |
| `DATABASE_URL` | sqlite local | Verificar permisos de escritura |
| `RATE_LIMIT_AUTH` | 10/minute | Ajustar si hay falsos 429 en demos |
| `DEBUG` | false | true solo en desarrollo |

---

## Health check

**Endpoint:** `GET /health`

| Campo | Significado |
|-------|-------------|
| `status` | `ok` si el proceso responde |
| `version` | Versión semver del paquete |
| `timestamp` | UTC ISO8601 del servidor |

No valida conectividad profunda a DB. Para readiness estricto, extender con query `SELECT 1`.

---

## Incidentes comunes

### 1. HTTP 429 en registro/login

**Síntoma:** clientes reciben `"Rate limit exceeded"`.

**Causa:** demasiadas peticiones a `/api/v1/auth/*` desde la misma IP.

**Resolución:**
- Esperar ventana del limiter (1 minuto)
- Aumentar `RATE_LIMIT_AUTH` en `.env`
- En producción, revisar si es ataque o tráfico legítimo

### 2. HTTP 401 en rutas protegidas

**Síntoma:** `"Invalid or expired token"` o `"Not authenticated"`.

**Causas posibles:**
- Token expirado → re-login
- `SECRET_KEY` cambió → todos los tokens previos invalidados
- Header mal formado → debe ser `Authorization: Bearer <token>`

### 3. Base de datos bloqueada (SQLite)

**Síntoma:** `database is locked` en logs.

**Resolución:**
- Reducir workers Uvicorn a 1 con SQLite
- Migrar a PostgreSQL para concurrencia real

### 4. App no arranca: SECRET_KEY

**Síntoma:** `ValidationError` en startup.

**Resolución:**
- Definir `SECRET_KEY` con mínimo 32 caracteres en `.env`

---

## Logs

Uvicorn escribe a stdout. En Docker:

```bash
docker compose logs -f api
```

Campos útiles a monitorizar:
- Códigos 4xx/5xx por ruta
- Picos de 429
- Latencia p95 en `/api/v1/notes`

---

## Backup (SQLite)

```bash
cp forge_api.db "forge_api.db.$(date +%Y%m%d%H%M%S).bak"
```

En Docker:

```bash
docker compose exec api cp /app/data/forge_api.db /app/data/backup.db
```

---

## Despliegue GitHub Pages

El landing estático en `site/` se publica vía workflow `.github/workflows/pages.yml`.

1. Push a `main`
2. GitHub Actions → job `deploy`
3. URL: `https://anidroid1184.github.io/forge-api/`

Requisito: activar GitHub Pages con source "GitHub Actions" en settings del repo.

---

## Rollback

1. Identificar commit estable: `git log --oneline`
2. Revertir: `git revert <sha>` o redeploy imagen Docker anterior
3. Verificar `/health`
4. Ejecutar smoke test: registro → login → CRUD nota

---

## Smoke test post-despliegue

```bash
BASE=http://127.0.0.1:8000
curl -sf $BASE/health
curl -sf -X POST $BASE/api/v1/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"smoke@example.com","password":"SecurePass1"}'
```

Si todos los pasos responden 2xx, el despliegue básico es funcional.

---

## Contacto operativo

Responsable: mantenedor del repositorio GitHub. Escalar issues con etiqueta `incident` para seguimiento.
