"""Arranque de la demo alojada; no afecta el arranque local de Main.

Requiere PostgreSQL y contraseñas privadas configuradas en el proveedor.
No usar este entorno para datos reales.
"""
import os


def _valor_obligatorio(nombre: str, minimo: int = 1) -> str:
    valor = os.environ.get(nombre, "").strip()
    if len(valor) < minimo:
        raise RuntimeError(f"Falta configurar {nombre} o su valor es demasiado corto.")
    return valor


_url_bd = _valor_obligatorio("DATABASE_URL")
if not _url_bd.startswith(("postgresql://", "postgres://")):
    raise RuntimeError("DATABASE_URL debe apuntar a PostgreSQL.")
_valor_obligatorio("SECRET_KEY", 32)
_claves_demo = {
    "Admin2026!": _valor_obligatorio("DEMO_ADMIN_PASSWORD", 16),
    "Consejo2026!": _valor_obligatorio("DEMO_CONSEJO_PASSWORD", 16),
    "Residente2026!": _valor_obligatorio("DEMO_RESIDENTE_PASSWORD", 16),
}
if len(set(_claves_demo.values())) != 3 or any(v in _claves_demo for v in _claves_demo.values()):
    raise RuntimeError("Las tres claves demo deben ser distintas de las claves de ejemplo.")
os.environ["PERMITIR_SQLITE_FALLBACK"] = "false"
os.environ["PERMITIR_REGISTRO_ADMIN"] = "false"
os.environ.setdefault("CHATBOT_ENGINE", "local")

try:
    from app import seed
except Exception:
    raise RuntimeError("No se pudo conectar o inicializar la aplicación de prueba.") from None

_hashear_original = seed.hashear_password


def _hashear_demo_privada(password: str) -> str:
    return _hashear_original(_claves_demo.get(password, password))


seed.hashear_password = _hashear_demo_privada

try:
    from app.main import app
except Exception:
    raise RuntimeError("No se pudo iniciar la aplicación; revisa la conexión y las variables en Render.") from None

# La demo no envía correos: se cierran los dos registros públicos.
from starlette.responses import JSONResponse


@app.middleware("http")
async def _cerrar_registros_demo(request, call_next):
    if request.method == "POST" and request.url.path.rstrip("/") in ("/register", "/register/admin"):
        return JSONResponse({"detail": "El registro está desactivado en esta demo."}, status_code=403)
    return await call_next(request)
