# Forge API

API REST en **FastAPI** pensada como pieza de portafolio de nivel intermedio para roles de backend Python. Demuestra autenticación JWT, CRUD con ownership, validación estricta con Pydantic v2, documentación OpenAPI y rate limiting.

> **Demo en vivo (GitHub Pages):** [https://anidroid1184.github.io/forge-api/](https://anidroid1184.github.io/forge-api/)

---

## Por qué existe este proyecto

Los reclutadores y equipos técnicos suelen buscar evidencia concreta de que un candidato puede:

- Diseñar APIs REST claras y versionadas
- Implementar autenticación stateless (JWT) con hashing seguro de contraseñas
- Aplicar autorización por recurso (cada usuario solo ve lo suyo)
- Validar entradas y rechazar payloads maliciosos
- Documentar decisiones de arquitectura y operación
- Escribir tests que intentan **romper** el sistema, no solo cubrir el camino feliz

Forge API condensa esas competencias en un repositorio pequeño pero completo.

---

## Stack técnico

| Capa | Tecnología |
|------|------------|
| Framework | FastAPI ~0.115 |
| Servidor | Uvicorn |
| Validación | Pydantic v2 |
| Auth | python-jose (JWT) + passlib/bcrypt |
| Persistencia | SQLAlchemy 2 + SQLite |
| Rate limiting | slowapi (token bucket en memoria) |
| Tests | pytest + httpx (TestClient) |
| Calidad | ruff, mypy, detect-secrets, pip-audit |

---

## Características principales

### Autenticación JWT
- Registro con validación de contraseña (longitud, mayúsculas/minúsculas, no solo numérica)
- Login que devuelve `access_token` Bearer
- Endpoints protegidos con dependencia `get_current_user`

### CRUD de notas con ownership
- Cada nota pertenece a un usuario (`owner_id`)
- Un usuario **nunca** puede leer, editar ni borrar notas ajenas (404, no 403, para no filtrar existencia)

### Validación Pydantic v2
- Límites de longitud en título y contenido
- Rechazo de campos extra (`extra="forbid"`)
- Mensajes de error estructurados (422)

### Rate limiting
- Límite global configurable (`RATE_LIMIT_DEFAULT`)
- Límite más estricto en `/auth/*` (`RATE_LIMIT_AUTH`)
- Respuesta HTTP 429 con detalle

### Observabilidad básica
- `GET /health` — estado, versión y timestamp
- OpenAPI interactivo en `/docs`

---

## Inicio rápido (5 minutos)

### Requisitos
- Python 3.11+
- [uv](https://github.com/astral-sh/uv) o pip

### 1. Clonar e instalar

```bash
git clone https://github.com/anidroid1184/forge-api.git
cd forge-api
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### 2. Configurar entorno

```bash
cp .env.example .env
# Editar SECRET_KEY: openssl rand -hex 32
```

### 3. Ejecutar la API

```bash
forge-api
# o: uvicorn forge_api.main:app --reload
```

La API queda en `http://127.0.0.1:8000`. Documentación: `http://127.0.0.1:8000/docs`.

### 4. Flujo de prueba manual

```bash
# Registro
curl -s -X POST http://127.0.0.1:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"dev@example.com","password":"SecurePass1"}'

# Login
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"dev@example.com","password":"SecurePass1"}' | jq -r .access_token)

# Crear nota
curl -s -X POST http://127.0.0.1:8000/api/v1/notes \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Primera forja","content":"Contenido de prueba"}'
```

---

## Estructura del proyecto

```
forge-api/
├── src/forge_api/          # Código fuente
│   ├── api/                # Rutas y dependencias
│   ├── core/               # Seguridad y rate limit
│   ├── models/             # Modelos SQLAlchemy
│   ├── schemas/            # Esquemas Pydantic
│   ├── services/           # Lógica de negocio
│   ├── config.py
│   ├── database.py
│   └── main.py
├── tests/                  # Tests adversariales con pytest
├── docs/                   # Arquitectura, seguridad, runbook
├── site/                   # Landing estática (GitHub Pages)
└── .github/workflows/      # CI Pages
```

---

## Tests

Los tests están diseñados para **atacar** la API, no solo verificar respuestas 200:

| Área | Escenarios |
|------|------------|
| Auth | JWT inválido, expirado, firma alterada, subject ausente, usuario inexistente |
| Ownership | Usuario B intenta CRUD sobre recursos de usuario A |
| Validación | Payloads oversized, campos extra, título vacío, emails inválidos |
| Rate limit | Burst en `/auth/register` hasta recibir 429 |
| Seguridad | Strings de inyección SQL en login (sin bypass) |

```bash
pytest -v
```

---

## Docker (opcional)

```bash
cp .env.example .env
docker compose up --build
```

Healthcheck incluido. Datos SQLite persistidos en volumen `forge_data`.

---

## Pre-commit

```bash
pre-commit install
pre-commit run --all-files
```

Hooks: **ruff** (lint + format), **mypy**, **detect-secrets**, **pip-audit**.

---

## Documentación adicional

- [docs/architecture.md](docs/architecture.md) — capas, flujos y decisiones de diseño
- [docs/security.md](docs/security.md) — modelo de amenazas y controles
- [docs/runbook.md](docs/runbook.md) — operación, incidentes y despliegue

---

## Endpoints

| Método | Ruta | Auth | Descripción |
|--------|------|------|-------------|
| GET | `/health` | No | Health check |
| POST | `/api/v1/auth/register` | No | Registro |
| POST | `/api/v1/auth/login` | No | Login → JWT |
| GET | `/api/v1/notes` | Sí | Listar mis notas |
| POST | `/api/v1/notes` | Sí | Crear nota |
| GET | `/api/v1/notes/{id}` | Sí | Obtener nota propia |
| PATCH | `/api/v1/notes/{id}` | Sí | Actualizar nota propia |
| DELETE | `/api/v1/notes/{id}` | Sí | Eliminar nota propia |

---

## Variables de entorno

Ver [.env.example](.env.example). **Nunca** commitear `.env` con secretos reales.

---

## Licencia

MIT — ver [LICENSE](LICENSE).

---

## Autor

Proyecto de portafolio backend Python. Repositorio: [github.com/anidroid1184/forge-api](https://github.com/anidroid1184/forge-api).
