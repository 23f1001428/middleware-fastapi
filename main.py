from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from collections import defaultdict, deque
import uuid
import time

app = FastAPI()

EMAIL = "23f1001428@ds.study.iitm.ac.in"

# ----------------------------
# CORS Configuration
# ----------------------------

ALLOWED_ORIGINS = [
    "https://app-pyfh3d.example.com",
    "https://exam.sanand.workers.dev"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)

# ----------------------------
# Rate Limiter
# ----------------------------

LIMIT = 12
WINDOW = 10

clients = defaultdict(deque)

# ----------------------------
# Middleware
# ----------------------------

@app.middleware("http")
async def request_context_and_rate_limit(request: Request, call_next):

    # Request ID
    request_id = request.headers.get("X-Request-ID")

    if not request_id:
        request_id = str(uuid.uuid4())

    request.state.request_id = request_id

    # Client ID
    client_id = request.headers.get("X-Client-Id", "anonymous")

    now = time.time()

    bucket = clients[client_id]

    while bucket and now - bucket[0] > WINDOW:
        bucket.popleft()

    if len(bucket) >= LIMIT:
        return JSONResponse(
            status_code=429,
            content={"detail": "Rate limit exceeded"},
            headers={
                "X-Request-ID": request_id
            }
        )

    bucket.append(now)

    response = await call_next(request)

    response.headers["X-Request-ID"] = request_id

    return response

# ----------------------------
# Endpoint
# ----------------------------

@app.get("/ping")
def ping(request: Request):

    return {
        "email": EMAIL,
        "request_id": request.state.request_id
    }