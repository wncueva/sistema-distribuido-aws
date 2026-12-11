# Sistema Distribuido con Identidad JWT y Alertas Automaticas (AWS + Grafana + Telegram)

Dos microservicios en Python (Flask) desplegados con Docker Compose en una instancia EC2, observados con Prometheus y Grafana, con alertas hacia un bot de Telegram.

## Arquitectura

```
Cliente / script --> auth-service :8081   (/auth/login, /auth/verify)  emite JWT HS256 (sub, role, exp)
        |
        +-- Bearer JWT --> transactions-api :8082  (/api/pagos, /api/error, /api/admin/reportes)
                              valida firma, expiracion y rol con el mismo secreto

auth-service y transactions-api --/metrics--> Prometheus :9090 (solo localhost de la EC2)
Prometheus --> Grafana :3000 --(Alerting)--> Bot de Telegram --> grupo de operaciones
```

## Endpoints

| Servicio | Metodo y ruta | Proteccion | Respuestas |
|---|---|---|---|
| auth-service | POST /auth/login | publica | 200 con token, 401 credenciales invalidas |
| auth-service | GET /auth/verify | Bearer JWT | 200 con claims, 401 token invalido o expirado |
| transactions-api | GET /api/pagos | Bearer JWT | 200, 401 |
| transactions-api | GET /api/error | Bearer JWT | 500 (fallo simulado) |
| transactions-api | GET /api/admin/reportes | Bearer JWT, rol admin | 200, 401, 403 |
| ambos | GET /health, GET /metrics | publica | 200 |

Usuarios: `admin` (rol admin) y `cliente` (rol cliente). Las contrasenas salen de `.env`.

## Metricas (formato Prometheus en /metrics)

- `http_requests_total{service, method, endpoint, status}`
- `http_request_duration_seconds_bucket{service, method, endpoint, le}`

## Puesta en marcha

```bash
cp .env.example .env        # editar con valores reales; .env no se sube a Git
docker compose up -d --build
docker compose ps
```

Grafana: `http://<IP_EC2>:3000` (usuario `admin`, contrasena `GRAFANA_PASSWORD`). El datasource Prometheus y el tablero "Sistema Distribuido - Identidad y API" se cargan automaticamente. El contact point de Telegram y las reglas de alerta se configuran desde la interfaz (ver GUIA_EQUIPO.md), porque el token del bot no debe guardarse en el repositorio.

## Simulacion de incidentes

```bash
export ADMIN_PASSWORD=... CLIENTE_PASSWORD=...
./scripts/simulate.sh
```

Ejecuta tres escenarios: flujo normal, incidente de seguridad (401/403) e incidente operativo (500), mas un periodo de recuperacion para que llegue RESOLVED.

## Seguridad

- `.env`, claves `.pem` y tokens de Telegram nunca se versionan (`.gitignore`).
- Security Group con puertos minimos y origen restringido a las IPs del equipo.
- Prometheus solo escucha en `127.0.0.1` de la instancia.
- El contenedor de cada servicio corre con un usuario sin privilegios.
