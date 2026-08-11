# Seguridad — Forge API

<!-- Generated: 2026-08-11 21:00:00 UTC -->

## Modelo de amenazas (resumido)

| Amenaza | Control implementado |
|---------|---------------------|
| Robo de credenciales | bcrypt con passlib; nunca se almacena password en claro |
| Token JWT falsificado | Firma HS256 con `SECRET_KEY`; rechazo si firma inválida |
| Token expirado reutilizado | Claim `exp` validado por python-jose |
| Escalada horizontal (acceso a notas ajenas) | Filtro `owner_id` en todas las queries de notas |
| Enumeration de recursos | 404 uniforme para nota inexistente o ajena |
| Fuerza bruta en login | Rate limit en endpoints `/auth/*` |
| Payload oversized / DoS ligero | Límites Pydantic en title (200) y content (10 000) |
| Inyección SQL | SQLAlchemy ORM parametrizado; sin SQL crudo |
| Secretos en repo | `.gitignore`, detect-secrets pre-commit, `.env.example` sin secretos reales |

## Autenticación

### Hashing de contraseñas

- Algoritmo: **bcrypt** vía passlib `CryptContext`.
- Política mínima en registro:
  - 8–128 caracteres
  - Al menos una mayúscula y una minúscula
  - No puede ser enteramente numérica

### JWT

- Algoritmo: `HS256` (configurable vía `JWT_ALGORITHM`).
- Payload mínimo: `sub` (email), `exp` (unix timestamp).
- Duración por defecto: 30 minutos (`ACCESS_TOKEN_EXPIRE_MINUTES`).

**Rotación de secretos:** cambiar `SECRET_KEY` invalida todos los tokens emitidos. Planificar ventana de mantenimiento.

## Autorización

- Esquema HTTP Bearer.
- Dependencia centralizada `get_current_user` — imposible acceder a rutas de notas sin usuario válido.
- Servicios nunca confían en `owner_id` enviado por el cliente; se deriva del usuario autenticado.

## Rate limiting

- Implementación: slowapi con storage `memory://`.
- **Limitación conocida:** en despliegue multi-réplica, cada instancia mantiene su propio bucket. Para producción usar Redis como backend de slowapi.

## Validación de entrada

- Pydantic v2 con `extra="forbid"` en modelos de entrada.
- Emails validados con `EmailStr` + email-validator.
- Strip de whitespace en títulos/contenido.

## Headers y transporte

- En producción: terminar TLS en reverse proxy (nginx, Caddy, load balancer).
- No se exponen stack traces en respuestas de error (comportamiento default FastAPI en prod sin `debug`).

## Checklist pre-producción

- [ ] Generar `SECRET_KEY` criptográficamente aleatoria (`openssl rand -hex 32`)
- [ ] `DEBUG=false`
- [ ] HTTPS obligatorio
- [ ] Backups de base de datos
- [ ] Rate limit respaldado por Redis
- [ ] Logging estructurado sin PII ni tokens
- [ ] Escaneo de dependencias (`pip-audit`) en CI
- [ ] Revisión periódica de advisories de FastAPI/SQLAlchemy

## Tests de seguridad incluidos

Los tests en `tests/` cubren escenarios adversariales:

- JWT manipulado, expirado, sin subject, firmado con clave incorrecta
- Intento de bypass de auth sin header o con esquema incorrecto
- Usuario B accediendo recursos de usuario A (read/update/delete/list)
- Payloads de inyección en login
- Campos extra maliciosos (`is_admin: true`)
- Burst de requests hasta 429

Ejecutar: `pytest -v tests/test_auth_adversarial.py tests/test_notes_ownership.py`

## Reporte de vulnerabilidades

Si encuentras un problema de seguridad, abre un issue privado o contacta al mantenedor del repositorio. No publiques exploits activos en issues públicos.
