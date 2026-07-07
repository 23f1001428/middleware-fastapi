from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from collections import defaultdict, deque
import uuid
import time

app = FastAPI()

EMAIL = "23f1001428@ds.study.iitm.ac.in"

ALLOWED_ORIGINS = [
    "https://app-pyfh3d.example.com",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

LIMIT = 12
WINDOW = 10

clients = defaultdict(deque)


@app.middleware("http")
async def middleware(request: Request, call_next):

    request_id = request.headers.get("X-Request-ID")

    if request_id is None:
        request_id = str(uuid.uuid4())

    client = request.headers.get("X-Client-Id", "anonymous")

    now = time.time()

    q = clients[client]

    while q and now - q[0] > WINDOW:
        q.popleft()

    if len(q) >= LIMIT:
        return JSONResponse(
            status_code=429,
            content={"detail": "Rate limit exceeded"},
            headers={
                "X-Request-ID": request_id
            }
        )

    q.append(now)

    request.state.request_id = request_id

    response = await call_next(request)

    response.headers["X-Request-ID"] = request_id

    return response


@app.get("/ping")
def ping(request: Request):
    return {
        "email": EMAIL,
        "request_id": request.state.request_id
    }