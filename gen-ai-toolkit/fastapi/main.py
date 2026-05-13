# -*- coding: utf-8 -*-
"""FastAPI application for KB-centric GAIT API.

All KB-scoped endpoints are prefixed with ``/{kb_name}/``.
The KB registry is loaded from ``kbase.json`` at startup.

To run the application::

    fastapi run main.py --app app

To stop the application::

    pkill -f main.py
"""

import importlib
import logging
import os
import secrets
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import AsyncExitStack, asynccontextmanager

import litellm
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from huggingface_hub.utils import disable_progress_bars
from litellm.caching.caching import Cache
from starlette.middleware.sessions import SessionMiddleware

disable_progress_bars()

from gait import (
    DialogManager,
    Encoder,
    FeedbackManager,
    KBManager,
    TaskManager,
)
from settings import get_settings

load_dotenv()
litellm.cache = Cache()


# ---------------------------------------------------------------------------
# Lifespan
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(
    app_: FastAPI,
):
    """Manage the application lifespan for startup and shutdown events."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(message)s",
        datefmt="%H:%M:%S",
    )
    logger = logging.getLogger(__name__)
    logger.setLevel(logging.INFO)
    app_.state.logger = logger

    settings = get_settings()
    app_.state.settings = settings

    # Initialize KB Manager from kbase.json
    app_.state.kb_manager = KBManager.load()
    logger.info(f"Loaded KBs: {app_.state.kb_manager.names}")

    # Initialize managed resources via AsyncExitStack to avoid deep nesting.
    async with AsyncExitStack() as stack:
        app_.state.feedback_manager = await stack.enter_async_context(
            FeedbackManager.create(
                settings.feedback_provider, **settings.feedback_kwargs
            )
        )
        logger.info(f"FeedbackManager: {settings.feedback_provider}")

        app_.state.task_manager = await stack.enter_async_context(
            TaskManager.instance()
        )

        app_.state.executor = stack.enter_context(
            ThreadPoolExecutor(max_workers=os.cpu_count())
        )

        app_.state.dialog_manager = DialogManager.instance()
        app_.state.encoder = Encoder.instance()
        logger.info(f"Encoder: {app_.state.encoder.name}")
        yield


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(
    docs_url=None,
    title=get_settings().title,
    version=get_settings().version,
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------

app.add_middleware(GZipMiddleware, minimum_size=1000)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Session-Id"],
)

app.add_middleware(
    SessionMiddleware,
    secret_key=os.environ.get("GAIT_SECRET_KEY", secrets.token_urlsafe()),
)

# ---------------------------------------------------------------------------
# Static files
# ---------------------------------------------------------------------------

if os.path.exists("webapp-react/dist"):
    app.mount(
        "/webapp-react",
        StaticFiles(directory="webapp-react/dist", html=True),
        name="webapp-react",
    )
else:
    print("**** Folder 'webapp-react/dist' not found. Skipping mounting ****")

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

from routes.system import router as system_router
from routes.fel import router as fel_router
from routes.fel0 import router as fel0_router
from routes.fel1 import router as fel1_router
from routes.fel2 import router as fel2_router
from routes.chat import router as chat_router
from routes.layers import router as layers_router
from routes.routes import router as routes_router
from routes.embeddings import router as embeddings_router
from routes.dialog import router as dialog_router
from routes.kbase import router as kbase_router

from routes.feedback import router as feedback_router
from routes.skills import router as skills_router
from routes.graphs import router as graphs_router
from routes.prepare import router as prepare_router

try:
    from routes.arcgis import router as arcgis_router
except ImportError:
    arcgis_router = None

app.include_router(system_router)
app.include_router(fel_router)
app.include_router(fel0_router)
app.include_router(fel1_router)
app.include_router(fel2_router)
app.include_router(chat_router)
app.include_router(layers_router)
app.include_router(routes_router)
app.include_router(embeddings_router)
app.include_router(dialog_router)
app.include_router(kbase_router)
app.include_router(feedback_router)
app.include_router(skills_router)
app.include_router(graphs_router)
app.include_router(prepare_router)
if arcgis_router is not None:
    app.include_router(arcgis_router)

# ---------------------------------------------------------------------------
# Chainlit (optional)
# ---------------------------------------------------------------------------

if importlib.util.find_spec("chainlit") and bool(
    os.getenv("GAIT_ENABLE_CHAINLIT", None)
):
    from chainlit.utils import mount_chainlit

    mount_chainlit(app=app, target="rag/rag.py", path="/rag")
else:
    print("**** Chainlit app is not enabled. Skipping mounting ****")

# ---------------------------------------------------------------------------
# Direct execution
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn

    if os.name == "posix" and sys.platform == "darwin":
        import multiprocessing

        print(f"Using fork with {multiprocessing.cpu_count()} CPU cores.")
        multiprocessing.set_start_method("fork")

    uvicorn.run(
        app=app,
        host="0.0.0.0",
        port=8000,
        log_level=logging.INFO,
        log_config=None,
        # ssl_certfile=os.path.expanduser(os.path.join("~", "cert.crt")),
        # ssl_keyfile=os.path.expanduser(os.path.join("~", "cert.key"))
    )
