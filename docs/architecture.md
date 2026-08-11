# Arquitectura — Forge API

<!-- Generated: 2026-08-11 21:00:00 UTC -->

## Visión general

Forge API sigue una arquitectura en capas dentro de un monolito modular. Cada capa tiene una responsabilidad clara y las dependencias fluyen hacia adentro: rutas → servicios → modelos/persistencia.

```
Cliente HTTP
    │
    ▼
┌─────────────────────────────────────┐
│  FastAPI (main.py)                  │
│  • Middleware rate limit (slowapi)  │
│  • Lifespan: init DB                │
└──────────────┬──────────────────────┘
               │
    ┌──────────┼──────────┐
    ▼          ▼          ▼
 health     auth       notes
 routes     routes     routes
    │          │          │
    └──────────┼──────────┘
               ▼
        api/deps.py
     get_current_user()
               │
               ▼
        services/
     user_service
     note_service
               │
               ▼
        models/ + SQLAlchemy
               │
               ▼
           SQLite
```

## Capas

### 1. Presentación (`api/routes/`)

- Define contratos HTTP: métodos, códigos de estado, modelos de respuesta.
- No contiene lógica de negocio ni consultas SQL directas.
- Delega autenticación a `api/deps.get_current_user`.

### 2. Esquemas (`schemas/`)

- Modelos Pydantic v2 para entrada/salida.
- Validación declarativa: longitudes, email, campos prohibidos.
- Separación explícita entre `UserCreate` (registro) y `UserRead` (respuesta sin password).

### 3. Servicios (`services/`)

- Orquestan operaciones de negocio.
- Aplican reglas de ownership en consultas (`owner_id == current_user.id`).
- Único lugar donde se hace `commit()` de transacciones.

### 4. Persistencia (`models/`, `database.py`)

- SQLAlchemy 2.0 con estilo `Mapped[]`.
- SQLite para simplicidad de portafolio; migrable a PostgreSQL cambiando `DATABASE_URL`.
- Relación `User` 1:N `Note` con `CASCADE` en delete.

### 5. Core transversal (`core/`)

- **security.py**: hashing bcrypt, emisión/validación JWT con python-jose.
- **rate_limit.py**: instancia global de slowapi con storage en memoria.

## Flujo de autenticación

1. Cliente envía email + password a `POST /api/v1/auth/login`.
2. `user_service.authenticate_user` verifica hash con passlib.
3. `create_access_token` firma JWT HS256 con `sub=email` y `exp`.
4. Cliente incluye `Authorization: Bearer <token>` en rutas protegidas.
5. `get_current_user` decodifica JWT, carga usuario por email, rechaza si no existe.

## Flujo CRUD de notas

1. Ruta recibe `current_user` vía dependencia.
2. Servicio filtra siempre por `owner_id`.
3. Si el recurso no existe **o** no pertenece al usuario → 404 uniforme.
4. Esto evita enumeration attacks (no se distingue "no existe" vs "no es tuyo").

## Configuración

- `config.py` usa `pydantic-settings` con caché LRU.
- Variables sensibles (`SECRET_KEY`) vienen de entorno, nunca hardcodeadas.
- Límites de rate configurable por entorno.

## Decisiones de diseño

| Decisión | Alternativa descartada | Razón |
|----------|------------------------|-------|
| SQLite | PostgreSQL | Menor fricción para evaluadores; Docker listo para prod-like |
| JWT stateless | Sessions en Redis | Simplicidad; escala horizontal requiere rotación de secretos |
| 404 en ownership | 403 Forbidden | No revelar existencia de IDs ajenos |
| slowapi in-memory | Redis rate limit | Suficiente para demo; documentado como limitación |
| Monolito modular | Microservicios | Scope de portafolio; módulos pequeños facilitan extracción futura |

## Extensibilidad

- **Refresh tokens**: añadir tabla `refresh_tokens` y endpoint `/auth/refresh`.
- **PostgreSQL**: cambiar `DATABASE_URL`, añadir Alembic para migraciones.
- **Observabilidad**: middleware de request-id + export OpenTelemetry.
- **RBAC**: roles en `User`, decorador de permisos sobre servicios.

## Versionado de API

Prefijo `/api/v1` permite introducir breaking changes en v2 sin afectar clientes existentes.
