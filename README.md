# easy-rfc

Portal web para discutir y comentar documentación técnica en grupos de trabajo.

Consulta [`SPEC.md`](SPEC.md) para la especificación completa.

## Estructura

```
server/   → API Python (FastAPI + SQLite)
web/      → frontend Angular + Bootstrap
```

## Servidor

```bash
cd server
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env        # ajusta las credenciales si quieres
.venv/bin/uvicorn app.main:app --reload
```

- Documentación interactiva (OpenAPI): http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health
- El arranque crea el usuario administrador (por defecto `admin` / `admin`).

### Tests

```bash
cd server
.venv/bin/python -m pytest
```

## Frontend

```bash
cd web
npm install
npm start                  # sirve en http://localhost:4200
```

La URL de la API está en `web/src/app/core/api.service.ts` (`API_URL`, por defecto `http://localhost:8000`).

## Funcionalidades implementadas

- **Auth** local (JWT) con usuario administrador inicial.
- **Documentos**: subida de `.md`, creación desde repositorio Git, listado y detalle.
- **Comentarios**: generales, anclados a un fragmento de texto (selección en el documento) y respuestas encadenadas.
- **Admin**: gestión de usuarios, grupos (con miembros), repositorios fuente y documentos (asignar a grupo + fecha límite, cerrar debate, eliminar).
- **Vista de documento**: markdown renderizado, margen derecho de comentarios, texto zoomable.

## Pendiente

- [ ] Autenticación LDAP (hay un stub en `server/app/ldap.py` y el modelo de datos preparado).
