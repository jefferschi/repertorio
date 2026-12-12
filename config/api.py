from ninja import NinjaAPI
from ninja.security import django_auth

from palco.api import router as palco_router

# Autenticação pela sessão do Django (o mesmo login do site).
api = NinjaAPI(
    title="Repertório API",
    version="1",
    auth=django_auth,
    urls_namespace="api",
    docs_url="/docs",
)
api.add_router("/", palco_router)
