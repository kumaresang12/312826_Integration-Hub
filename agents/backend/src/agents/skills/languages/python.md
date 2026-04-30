## Python source code rules

### Reading a Python file

- Identify the Python version from syntax clues: f-strings and type hints indicate 3.6+, walrus operator (`:=`) indicates 3.8+, `match` statement indicates 3.10+.
- Identify the web framework before converting:
  - `from flask import Flask` / `app = Flask(__name__)` — Flask
  - `from fastapi import FastAPI` / `app = FastAPI()` — FastAPI
  - `from django.urls import path` / `urlpatterns` — Django
  - `from starlette` — Starlette (FastAPI's underlying layer)
- Note every `__init__.py` — it defines the package structure. Preserve import paths.
- Decorators encode critical behaviour — never drop them silently:
  - `@app.route` / `@router.get` / `@router.post` — HTTP route binding
  - `@login_required` / `@require_http_methods` — auth/access guards
  - `@staticmethod` / `@classmethod` / `@property` — method types
  - `@celery.task` / `@shared_task` — async task registration

### Mapping Python constructs

| Python construct | Target equivalent |
|---|---|
| `def` function | Regular function |
| `async def` / `await` | async function + await in target |
| `@app.route("/path", methods=["GET"])` | GET route handler |
| `@router.post("/path", response_model=MySchema)` | POST route handler with typed response |
| `class MySchema(BaseModel)` (Pydantic) | Request/response DTO — preserve all field names and types exactly |
| `class MyModel(Base)` (SQLAlchemy) | ORM model — see database.md for safety rules |
| `Depends(get_db)` (FastAPI) | Dependency injection — preserve the injection boundary |
| `Optional[T]` / `T | None` | Nullable type in target |
| `List[T]` / `list[T]` | Typed list |
| `Dict[K, V]` / `dict[K, V]` | Typed map/object |
| `dataclass` | Value object / record / struct in target |
| List comprehension `[x for x in y if z]` | map/filter or equivalent loop |
| Generator expression | Lazy iterator / stream |
| Context manager `with open(...) as f` | try/finally or `using` block |
| `*args` / `**kwargs` | Variadic positional / keyword parameters |
| `__str__` / `__repr__` | toString / toString equivalent |
| `__eq__` / `__hash__` | Equals / hashCode equivalent |
| `raise HTTPException(status_code=404)` | 404 error response — preserve the status code |

### Pydantic models

- Field names in Pydantic models are the API contract — never rename them during conversion.
- `Field(default=...)`, `Field(alias=...)`, and `validator` decorators encode constraints — preserve them as equivalent validators in the target.
- If the target framework has its own schema system (e.g. Zod, class-validator, Joi), map each Pydantic field to the equivalent constraint.

### Async patterns

- FastAPI route handlers are often `async def` — map to `async` route handlers in the target.
- `await asyncio.gather(...)` maps to `Promise.all(...)` in JavaScript or equivalent parallel execution.
- Do not convert `async def` to a synchronous function unless the target framework has no async support.

### Module structure

- A Python package is a directory with `__init__.py`. In the target language, preserve the same module hierarchy (directory structure and import paths).
- Relative imports (`from . import foo`, `from ..utils import bar`) must be converted to equivalent relative imports in the target language.
