import os
import time
from datetime import datetime, timedelta, timezone

import jwt
from flask import Flask, Response, g, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

SERVICE = "auth-service"
ISSUER = "auth-service"


def _require_env(name):
    value = os.environ.get(name, "")
    if not value:
        raise RuntimeError(f"Falta la variable de entorno {name}")
    return value


JWT_SECRET = _require_env("JWT_SECRET")
if len(JWT_SECRET.encode()) < 32:
    raise RuntimeError("JWT_SECRET debe tener al menos 32 caracteres")
JWT_TTL_SECONDS = int(os.environ.get("JWT_TTL_SECONDS", "900"))

USERS = {
    "admin": {"hash": generate_password_hash(_require_env("ADMIN_PASSWORD")), "role": "admin"},
    "cliente": {"hash": generate_password_hash(_require_env("CLIENTE_PASSWORD")), "role": "cliente"},
}

app = Flask(__name__, static_folder=None)

REQUESTS = Counter(
    "http_requests_total", "Peticiones HTTP", ["service", "method", "endpoint", "status"]
)
LATENCY = Histogram(
    "http_request_duration_seconds",
    "Latencia de peticiones HTTP",
    ["service", "method", "endpoint"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2, 5),
)


@app.before_request
def _start_timer():
    g.t0 = time.perf_counter()


@app.after_request
def _record_metrics(resp):
    if request.path in ("/metrics", "/health"):
        return resp
    endpoint = request.url_rule.rule if request.url_rule else "unmatched"
    REQUESTS.labels(SERVICE, request.method, endpoint, str(resp.status_code)).inc()
    elapsed = time.perf_counter() - getattr(g, "t0", time.perf_counter())
    LATENCY.labels(SERVICE, request.method, endpoint).observe(elapsed)
    return resp


@app.errorhandler(HTTPException)
def _http_error(e):
    return jsonify(error=e.description), e.code


@app.errorhandler(Exception)
def _unexpected_error(e):
    app.logger.exception("error no controlado")
    return jsonify(error="error interno"), 500


@app.post("/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    username = data.get("username")
    password = data.get("password")
    user = USERS.get(username) if isinstance(username, str) else None
    if user is None or not isinstance(password, str) or not check_password_hash(user["hash"], password):
        return jsonify(error="credenciales invalidas"), 401
    now = datetime.now(timezone.utc)
    payload = {
        "iss": ISSUER,
        "sub": username,
        "role": user["role"],
        "iat": now,
        "exp": now + timedelta(seconds=JWT_TTL_SECONDS),
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
    return jsonify(access_token=token, token_type="Bearer", expires_in=JWT_TTL_SECONDS)


@app.get("/auth/verify")
def verify():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return jsonify(valid=False, error="falta Authorization: Bearer <token>"), 401, {"WWW-Authenticate": "Bearer"}
    try:
        claims = jwt.decode(
            header[7:].strip(),
            JWT_SECRET,
            algorithms=["HS256"],
            issuer=ISSUER,
            options={"require": ["exp", "sub", "iss"]},
        )
    except jwt.ExpiredSignatureError:
        return jsonify(valid=False, error="token expirado"), 401, {"WWW-Authenticate": "Bearer"}
    except jwt.InvalidTokenError:
        return jsonify(valid=False, error="token invalido"), 401, {"WWW-Authenticate": "Bearer"}
    exp = datetime.fromtimestamp(claims["exp"], tz=timezone.utc).isoformat()
    return jsonify(valid=True, sub=claims["sub"], role=claims.get("role"), exp=exp)


@app.get("/health")
def health():
    return jsonify(status="UP")


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)


def _init_series():
    # Crea las series en 0 desde el arranque para que increase() funcione con el primer evento
    for rule in app.url_map.iter_rules():
        if rule.rule in ("/metrics", "/health"):
            continue
        for method in sorted(rule.methods - {"HEAD", "OPTIONS"}):
            for status in ("200", "401", "403", "500"):
                REQUESTS.labels(SERVICE, method, rule.rule, status)
            LATENCY.labels(SERVICE, method, rule.rule)


_init_series()
