#!/usr/bin/env bash
# Simulacion de incidentes. Ejecutar en la EC2 con ADMIN_PASSWORD y CLIENTE_PASSWORD exportadas.
# Variables opcionales: AUTH_URL, API_URL, PAUSA (segundos entre peticiones), RECUPERACION (segundos)
set -u
AUTH="${AUTH_URL:-http://localhost:8081}"
API="${API_URL:-http://localhost:8082}"
PAUSA="${PAUSA:-1}"
RECUPERACION="${RECUPERACION:-180}"
ADMIN_PASSWORD="${ADMIN_PASSWORD:?Define ADMIN_PASSWORD}"
CLIENTE_PASSWORD="${CLIENTE_PASSWORD:?Define CLIENTE_PASSWORD}"

login() {
  curl -s -X POST "$AUTH/auth/login" -H 'Content-Type: application/json' \
    -d "{\"username\":\"$1\",\"password\":\"$2\"}" \
    | sed -n 's/.*"access_token": *"\([^"]*\)".*/\1/p'
}
code() { curl -s -o /dev/null -w "%{http_code}" "$@"; }

echo "== Escenario 1: flujo normal =="
TOKEN=$(login admin "$ADMIN_PASSWORD")
if [ -z "$TOKEN" ]; then echo "No se obtuvo token. Revisa ADMIN_PASSWORD y que auth-service este arriba."; exit 1; fi
echo "Token obtenido (${#TOKEN} caracteres)"
echo "GET /api/pagos con token valido: $(code "$API/api/pagos" -H "Authorization: Bearer $TOKEN") (esperado 200)"
CT=$(login cliente "$CLIENTE_PASSWORD")
echo "GET /api/admin/reportes con rol cliente: $(code "$API/api/admin/reportes" -H "Authorization: Bearer $CT") (esperado 403)"
echo "GET /api/admin/reportes con rol admin: $(code "$API/api/admin/reportes" -H "Authorization: Bearer $TOKEN") (esperado 200)"

echo "== Escenario 2: incidente de seguridad (Alerta 2) =="
BAD="${TOKEN:0:${#TOKEN}-5}AAAAA"
for i in $(seq 1 15); do
  echo "Login incorrecto $i: $(code -X POST "$AUTH/auth/login" -H 'Content-Type: application/json' -d '{"username":"admin","password":"incorrecta"}') (esperado 401)"
  echo "Token alterado $i: $(code "$API/api/pagos" -H "Authorization: Bearer $BAD") (esperado 401)"
  sleep "$PAUSA"
done

echo "== Escenario 3: incidente operativo (Alerta 1) =="
TOKEN=$(login admin "$ADMIN_PASSWORD")
for i in $(seq 1 15); do
  echo "GET /api/error $i: $(code "$API/api/error" -H "Authorization: Bearer $TOKEN") (esperado 500)"
  sleep "$PAUSA"
done

echo "== Recuperacion: solo trafico normal durante ${RECUPERACION}s =="
FIN=$((SECONDS + RECUPERACION))
while [ $SECONDS -lt $FIN ]; do
  code "$API/api/pagos" -H "Authorization: Bearer $TOKEN" > /dev/null
  sleep 5
done
echo "Fin. En Telegram deben verse FIRING y luego RESOLVED para ambas alertas."
