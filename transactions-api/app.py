import os
import time
from functools import wraps

import jwt
from flask import Flask, Response, g, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from werkzeug.exceptions import HTTPException

SERVICE = "transactions-api"
ISSUER = "auth-service"

JWT_SECRET = os.environ.get("JWT_SECRET", "")
if len(JWT_SECRET.encode()) < 32:
    raise RuntimeError("JWT_SECRET debe definirse y tener al menos 32 caracteres")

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


class AuthError(Exception):
    pass


def _decode_token():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise AuthError("falta Authorization: Bearer <token>")
    try:
        return jwt.decode(
            header[7:].strip(),
            JWT_SECRET,
            algorithms=["HS256"],
            issuer=ISSUER,
            options={"require": ["exp", "sub", "iss"]},
        )
    except jwt.ExpiredSignatureError:
        raise AuthError("token expirado")
    except jwt.InvalidTokenError:
        raise AuthError("token invalido")


def require_jwt(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            try:
                claims = _decode_token()
            except AuthError as e:
                return jsonify(error=str(e)), 401, {"WWW-Authenticate": "Bearer"}
            if roles and claims.get("role") not in roles:
                return jsonify(error="permisos insuficientes", rol=claims.get("role")), 403
            g.claims = claims
            return fn(*args, **kwargs)

        return wrapper

    return decorator


@app.get("/api/pagos")
@require_jwt()
def pagos():
    return jsonify(estado="OK", usuario=g.claims["sub"], monto=125.50, moneda="USD")


@app.get("/api/error")
@require_jwt()
def error():
    return jsonify(error="fallo simulado"), 500


@app.get("/api/admin/reportes")
@require_jwt("admin")
def reportes():
    return jsonify(reporte="solo admin", usuario=g.claims["sub"])


@app.get("/health")
def health():
    return jsonify(status="UP")


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)


def _init_series():
    for rule in app.url_map.iter_rules():
        if rule.rule in ("/metrics", "/health"):
            continue
        for method in sorted(rule.methods - {"HEAD", "OPTIONS"}):
            for status in ("200", "401", "403", "500"):
                REQUESTS.labels(SERVICE, method, rule.rule, status)
            LATENCY.labels(SERVICE, method, rule.rule)


_init_series()
