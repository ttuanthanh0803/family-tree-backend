from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from core.config import settings
from core.exceptions import AppException

from routers import member_routes, relationship_routes, tree_routes, data_routes, auth_routes, stats_routes, events_routes, user_routes

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json"
)

# Configure CORS from environment
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Global Exception Handler ──────────────────────────────────────────
@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message},
    )


# ── Routers ───────────────────────────────────────────────────────────
app.include_router(auth_routes.router, prefix=settings.API_V1_STR)
app.include_router(user_routes.router, prefix=settings.API_V1_STR)
app.include_router(member_routes.router, prefix=settings.API_V1_STR)
app.include_router(relationship_routes.router, prefix=settings.API_V1_STR)
app.include_router(tree_routes.router, prefix=settings.API_V1_STR)
app.include_router(data_routes.router, prefix=settings.API_V1_STR)
app.include_router(stats_routes.router, prefix=settings.API_V1_STR)
app.include_router(events_routes.router, prefix=settings.API_V1_STR)


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok", "version": settings.VERSION}


# ── Per-module Swagger Docs ───────────────────────────────────────────
import copy
from fastapi.openapi.docs import get_swagger_ui_html


@app.get("/docs/{module_name}", include_in_schema=False)
async def custom_swagger_ui_html(module_name: str):
    return get_swagger_ui_html(
        openapi_url=f"/openapi/{module_name}.json",
        title=f"{module_name.capitalize()} API Docs"
    )


@app.get("/openapi/{module_name}.json", include_in_schema=False)
async def get_custom_openapi(module_name: str):
    if not app.openapi_schema:
        app.openapi()
        
    schema = copy.deepcopy(app.openapi_schema)
    new_paths = {}
    
    for path, path_item in schema.get("paths", {}).items():
        new_methods = {}
        for method, operation in path_item.items():
            tags = operation.get("tags", [])
            if any(t.lower() == module_name.lower() for t in tags):
                new_methods[method] = operation
        if new_methods:
            new_paths[path] = new_methods
            
    def get_refs(obj, refs=None):
        if refs is None:
            refs = set()
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k == "$ref" and isinstance(v, str) and v.startswith("#/components/schemas/"):
                    refs.add(v.split("/")[-1])
                else:
                    get_refs(v, refs)
        elif isinstance(obj, list):
            for item in obj:
                get_refs(item, refs)
        return refs

    required_schemas = get_refs(new_paths)
    components = schema.get("components", {}).get("schemas", {})
    processing = list(required_schemas)
    visited = set(processing)
    
    while processing:
        current = processing.pop()
        if current in components:
            refs = get_refs(components[current])
            for ref in refs:
                if ref not in visited:
                    visited.add(ref)
                    processing.append(ref)
                    
    new_components = schema.get("components", {}).copy()
    if "schemas" in new_components:
        new_components["schemas"] = {
            name: comp for name, comp in components.items()
            if name in visited
        }
        
    schema["paths"] = new_paths
    schema["components"] = new_components
    return JSONResponse(schema)
