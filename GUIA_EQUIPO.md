# Guia del equipo (Francisco y Wendy) - version nube

Practica: Sistema Distribuido con Identidad JWT y alertas (AWS + Grafana + Telegram).
Presentacion: lunes 14-12-2026. Evaluacion conjunta: 16-12. Notas: 21-12.



## 1. Como se reparte el trabajo

Principio: Francisco hace todo lo que se puede hacer desde un navegador en cualquier PC (AWS, EC2, Grafana). Wendy hace lo que necesita una PC propia (Git, Telegram con celular o escritorio, grabar pantalla).

| Area | Responsable | Donde se hace |
|---|---|---|
| Repositorio GitHub (subir el zip, README) | Wendy | PC de Wendy |
| Bot y grupo de Telegram, token y Chat ID | Wendy | Telegram de Wendy |
| EC2, Security Group, Docker, despliegue | Francisco | Navegador, cualquier PC |
| Grafana: contact point, politica, 2 reglas | Francisco | Navegador, cualquier PC |
| Simulacion de incidentes | Francisco | Terminal del navegador (EC2 Instance Connect) |
| Capturas de la nube | Francisco | Cualquier PC, subir a Drive |
| Informe PDF | Los dos | Overleaf (navegador) |
| Video de respaldo de la simulacion | Wendy | PC de Wendy |

Los dos deben poder explicar y defender todo el sistema.

## 2. Reglas para Francisco al usar PC ajenas

1. Usar siempre una **ventana privada/incognito**.
2. No aceptar "guardar contrasena". No descargar claves ni archivos con secretos.
3. Al terminar: cerrar sesion en AWS (settings.aws.com), Telegram Web, GitHub y Drive, y cerrar la ventana privada.
4. Las capturas no se dejan en la PC: se suben de inmediato a la carpeta compartida de Drive "Evidencias SD-AWS" (crear una y compartirla entre los dos).
5. Entrar a AWS siempre por **https://settings.aws.com** con Builder ID (correo ESPE). AWS envia un codigo de un solo uso a ese correo, asi que hay que abrir el correo ESPE en la misma PC.
6. La consola de AWS puede tardar en abrir el terminal si la red bloquea WebSockets (algunas redes de universidad o VPN). Si falla, probar otra red o el hotspot del celular.

## 3. Supuestos (corregir si algo no aplica)

1. JWT propio con HS256, Flask, Docker Compose en un solo EC2. Ya esta en el zip.
2. Repositorio **publico** en GitHub, sin secretos (`.env` esta en `.gitignore`). Asi la EC2 clona sin credenciales.
3. Nadie usa clave `.pem`: el acceso a la EC2 es solo por el terminal del navegador (EC2 Instance Connect), sin key pair.
4. Wendy no necesita cuenta de AWS. Solo ve Grafana por el navegador.
5. Wendy tiene Telegram y crea el bot. Francisco ve los mensajes en el grupo desde su celular o Telegram Web.
6. Informe en LaTeX, negro simple, en Overleaf compartido.

## 4. Calendario

| Dia | Wendy | Francisco |
|---|---|---|
| Vie 11 (hoy) | Crear repo publico, subir el zip (seccion 5), crear bot de Telegram (seccion 6) | Lanzar EC2 y Security Group (seccion 7), instalar Docker |
| Sab 12 | Enviar a Francisco (por mensaje privado) el token del bot y su IP publica; crear proyecto Overleaf | Clonar, `.env`, `docker compose up`, verificar, Grafana y tablero (secciones 8 y 9) |
| Dom 13 | Informe en Overleaf, diagrama, grabar video de respaldo | Contact point, politica, 2 reglas, simulacion y capturas (secciones 10 y 11) |
| Lun 14 | Defensa (seccion 13) | Defensa |

## 5. Wendy: repositorio

1. En GitHub: New repository, nombre `sistema-distribuido-aws`, **Public**, sin README inicial.
2. Descomprimir `sistema-distribuido-aws.zip` y, dentro de la carpeta:

```
git init
git add .
git status
git commit -m "Sistema distribuido JWT + Prometheus + Grafana + Telegram"
git branch -M main
git remote add origin <URL_DEL_REPO>
git push -u origin main
```

3. Antes del commit, comprobar con `git status` que **no aparece `.env`** ni ningun `.pem`.
4. Enviar a Francisco la URL del repo.

## 6. Wendy: bot de Telegram

1. En Telegram, `@BotFather` -> `/newbot`. Guardar el token. **No pegarlo en archivos, repo, Drive ni informe.**
2. Crear el grupo de operaciones y agregar al bot y a Francisco.
3. En el grupo escribir `/start@nombre_del_bot`.
4. Abrir en el navegador `https://api.telegram.org/bot<TOKEN>/getUpdates`. En `"chat":{"id":...}` esta el Chat ID (normalmente negativo).
5. Enviar a Francisco por mensaje privado el token y el Chat ID. Francisco los pega solo en Grafana y borra el mensaje despues.
6. Wendy tambien le pasa su IP publica (buscar "cual es mi ip" en su navegador) para abrir Grafana.

## 7. Francisco: EC2 desde el navegador

Entrada: https://settings.aws.com -> proyecto Moonshot Mode -> Consola de AWS. No cambiar la region que trae el proyecto y anotarla (se usa abajo como `<REGION>`).

### 7.1 Lanzar la instancia

EC2 -> Launch instance:

- Nombre: `sd-aws-observabilidad`.
- AMI: Ubuntu Server 24.04 LTS (x86_64).
- Tipo: `c7i-flex.large` (4 GB). Si no aparece, `t3.small` y avisarme para agregar swap. No usar tipos t4g (ARM).
- Key pair: **Proceed without a key pair**. No hace falta `.pem`.
- Storage: 20 GiB gp3.
- Network settings: Create security group `sg-sd-aws`; en "Allow SSH traffic from" elegir **My IP** (temporal, se corrige en 7.2).
- Launch.

### 7.2 Security Group (hacerlo antes de conectar)

EC2 -> Security Groups -> `sg-sd-aws` -> Edit inbound rules. Dejar **solo** estas reglas:

| Tipo | Puerto | Origen | Para que |
|---|---|---|---|
| SSH | 22 | Prefix list `com.amazonaws.<REGION>.ec2-instance-connect` | Terminal del navegador |
| Custom TCP | 3000 | IP de Francisco (My IP) | Grafana |
| Custom TCP | 3000 | IP de Wendy (`x.x.x.x/32`) | Grafana |

- En el campo Source de la regla SSH, elegir "Custom" y escribir `ec2-instance-connect`; aparece la lista de prefijos de tu region. Borrar la regla "My IP" que puso el asistente.
- Los puertos 8081, 8082 y 9090 **no se abren**: la simulacion corre dentro de la EC2.
- Cada vez que Francisco cambie de PC o de red: Edit inbound rules -> agregar regla 3000 con My IP y descripcion `francisco-<lugar>`, y borrar las anteriores al terminar.
- Si en la defensa no se puede identificar la IP del salon, usar temporalmente 3000 desde `0.0.0.0/0` con contrasena fuerte de Grafana y **cerrarlo al terminar**.

### 7.3 Conectar

EC2 -> Instances -> seleccionar `sd-aws-observabilidad` -> Connect -> pestana **EC2 Instance Connect** -> usuario `ubuntu` -> Connect. Se abre un terminal en el navegador. Para pegar: Ctrl+Shift+V (o clic derecho -> Pegar).

Si no conecta: revisar que la regla SSH use la prefix list de tu region y que la instancia tenga IP publica. El navegador debe poder llegar al servicio de AWS (algunas redes lo bloquean).

La IP publica esta en el detalle de la instancia (Public IPv4 address). No detener la instancia hasta el 16-12: al detenerla cambia la IP.

### 7.4 Docker

```
sudo apt-get update && sudo apt-get install -y git curl
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker ubuntu
```

Cerrar la pestana del terminal y volver a pulsar Connect. Luego:

```
docker --version && docker compose version
```

## 8. Francisco: despliegue

```
git clone <URL_DEL_REPO>
cd sistema-distribuido-aws
cp .env.example .env
openssl rand -base64 48
nano .env
```

En `nano`: poner el resultado de `openssl` como `JWT_SECRET`, y contrasenas simples (sin espacios ni `$` ni `#`) para `ADMIN_PASSWORD`, `CLIENTE_PASSWORD` y `GRAFANA_PASSWORD`. Guardar con Ctrl+O, Enter, Ctrl+X. El `.env` solo vive en la EC2.

```
docker compose up -d --build
docker compose ps
curl -s localhost:8081/health
curl -s localhost:8082/health
```

El primer build tarda unos minutos. Los cuatro contenedores deben estar `Up`. Si un servicio se cae: `docker compose logs auth-service`.

Verificar que Prometheus ve los dos servicios (sin tunel):

```
curl -s localhost:9090/api/v1/targets | grep -o '"health":"[a-z]*"'
```

Deben salir dos `"health":"up"`.

## 9. Francisco: Grafana

1. Abrir `http://<IP_PUBLICA>:3000` (http, no https). Usuario `admin`, contrasena `GRAFANA_PASSWORD`.
2. El datasource Prometheus y el tablero "Sistema Distribuido - Identidad y API" (carpeta Observabilidad) ya vienen cargados.
3. Comprobar en Explore la consulta `up`: debe dar 1 para `auth-service` y `transactions-api`.

## 10. Francisco: Telegram y alertas en Grafana

### Contact point

Alerting -> Contact points -> Add contact point -> integracion Telegram. Pegar Bot API Token y Chat ID, pulsar **Test** y confirmar que llega el mensaje al grupo. En Message (opciones opcionales de Telegram):

```
{{ range .Alerts }}
{{ if eq .Status "firing" }}FIRING{{ else }}RESOLVED{{ end }} - {{ .Labels.alertname }}
Severidad: {{ .Labels.severity }}
Servicio: {{ .Labels.service }}
Valor: {{ .Annotations.valor }}
{{ end }}
```

Dejar desmarcado "Disable resolved message".

### Notification policy

Alerting -> Notification policies -> New child policy: matcher `severity = critical`, contact point Telegram. Timing: Group wait 10s, Group interval 1m, Repeat interval 1h. Con el Group interval por defecto (5 min) el RESOLVED tarda demasiado.

### Alerta 1: incidente operativo

- Nombre: `API Transacciones Errores 500`
- Query A (Prometheus), opcion Instant: `sum by (service) (increase(http_requests_total{status="500"}[1m]))`
- B = Reduce (Last), C = Threshold, Is above 5. Dejar los refId A, B, C.
- Labels: `severity=critical`, `tipo=operativo`
- Evaluar cada 10s, Pending period 0s. Si no permite 10s, usar 30s.
- No data -> Normal; Error -> Normal.
- Notificaciones: Use notification policy.
- Annotation `valor`: `{{ printf "%.0f" $values.B.Value }} errores HTTP 500 en 1 min`

### Alerta 2: incidente de seguridad

- Nombre: `Posible Fuerza Bruta Identidad`
- Query A (Instant): `sum by (service) (increase(http_requests_total{status=~"401|403"}[1m]))`
- Threshold: Is above 10
- Labels: `severity=critical`, `tipo=seguridad`
- Resto igual a la Alerta 1.
- Annotation `valor`: `{{ printf "%.0f" $values.B.Value }} respuestas 401/403 en 1 min`

El campo `service` del mensaje sale de la consulta (`sum by (service)`), por eso indica el servicio realmente afectado.

## 11. Francisco: simulacion y evidencias

En el terminal de la EC2 (corre en segundo plano para que no se pierda si se cae la pestana):

```
cd ~/sistema-distribuido-aws
set -a; . ./.env; set +a
nohup ./scripts/simulate.sh > simulacion.log 2>&1 &
tail -f simulacion.log
```

Dura unos 5 minutos (Ctrl+C sale del `tail` sin detener la simulacion). Esperado: 200 / 403 / 200 en el escenario 1, 401 en el 2, 500 en el 3 y luego trafico normal. En Telegram deben llegar FIRING y despues RESOLVED. Para ver el log completo despues: `cat simulacion.log`.

Si `./scripts/simulate.sh` no es ejecutable: `chmod +x scripts/simulate.sh`.

### Prueba de token expirado

```
set -a; . ./.env; set +a
sed -i 's/^JWT_TTL_SECONDS=.*/JWT_TTL_SECONDS=30/' .env
docker compose up -d
T=$(curl -s -X POST localhost:8081/auth/login -H 'Content-Type: application/json' -d "{\"username\":\"admin\",\"password\":\"$ADMIN_PASSWORD\"}" | sed -n 's/.*"access_token": *"\([^"]*\)".*/\1/p')
curl -s -w "\n%{http_code}\n" localhost:8082/api/pagos -H "Authorization: Bearer $T"
sleep 35
curl -s -w "\n%{http_code}\n" localhost:8082/api/pagos -H "Authorization: Bearer $T"
```

La primera llamada da 200 y la segunda 401 con "token expirado". Despues volver a 900:

```
sed -i 's/^JWT_TTL_SECONDS=.*/JWT_TTL_SECONDS=900/' .env
docker compose up -d
```

### Capturas (todas con fecha y hora visibles)

| Criterio | Captura |
|---|---|
| Identidad JWT | Login con token, `/auth/verify`, 401 token alterado, 401 token expirado, 403 con rol cliente (sale en `simulacion.log`) |
| AWS | Security Group con las 3 reglas; detalle de la instancia |
| Observabilidad | Tablero con los 4 paneles con datos, durante y despues de la simulacion |
| Grafana + Telegram | Contact point con Test OK (token tapado); las 2 reglas; mensajes con incidente, severidad, servicio y valor |
| Simulacion | `simulacion.log`; Telegram con FIRING y luego RESOLVED de las dos alertas |

Subir cada captura a Drive con nombre ordenado (`01-login.png`, `02-verify.png`, ...). En Windows: Win + Shift + S.

## 12. Informe PDF (Overleaf compartido, LaTeX negro simple)

Wendy crea el proyecto y comparte con Francisco. Estructura:

1. Introduccion y objetivo.
2. Arquitectura: diagrama con los dos flujos (JWT y alertas hacia Telegram).
3. Servicio de identidad: endpoints, claims `sub`, `role`, `exp`, codigos 200/401/403.
4. Despliegue en AWS: tabla del Security Group con la justificacion de cada puerto (solo 22 desde EC2 Instance Connect y 3000 desde IPs del equipo).
5. Observabilidad: Prometheus, metricas, los 4 paneles.
6. Reglas de alerta, contact point, politica y plantilla del mensaje.
7. Simulacion: salida del script y capturas FIRING y RESOLVED con hora.
8. Seguridad del repositorio.
9. Conclusiones y referencias (documentacion oficial de Flask, PyJWT, prometheus_client, Prometheus, Grafana Alerting, Telegram Bot API, AWS EC2 e EC2 Instance Connect, RFC 7519).

En las capturas, tapar el token del bot y el Chat ID.

## 13. Defensa del lunes 14

Antes de entrar (15 minutos):

1. Francisco abre la consola, confirma que la instancia sigue `running` y entra por Connect.
2. `docker compose ps` con los 4 contenedores `Up`.
3. Agregar al Security Group la IP de la PC del salon (regla 3000, My IP) y abrir Grafana.
4. Wendy tiene Telegram abierto con el grupo y el informe y el video de respaldo a mano.

En vivo: ejecutar una version corta de la simulacion (`PAUSA=1 RECUPERACION=120 ./scripts/simulate.sh`) con las variables cargadas como en la seccion 11, y mostrar FIRING y RESOLVED. Si algo falla, pasar al video de respaldo.

Despues de la defensa: cerrar sesion en la PC del salon y borrar la regla de IP de Grafana.

## 14. Problemas tipicos

- No abre el terminal en el navegador: regla SSH sin la prefix list de la region, o red que bloquea WebSockets. Probar otra red.
- Grafana no abre: la IP cambio; actualizar la regla del puerto 3000.
- El servicio no arranca: `JWT_SECRET` con menos de 32 caracteres o variable vacia (`docker compose logs auth-service`).
- 401 en `/api/error` en vez de 500: falta el header Bearer o el token vencio.
- Grafana sin datos: revisar los targets (seccion 8); deben estar `up`.
- No llega RESOLVED: "Disable resolved message" marcado o Group interval largo.
- Si el `.env` se subio a GitHub alguna vez: cambiar todo (revocar el token en BotFather, nuevo `JWT_SECRET`). Borrar el commit no basta.

## 15. Despues de la evaluacion

Cuando se publiquen las notas (21-12), terminar la instancia (Instances -> Instance state -> Terminate) para no gastar creditos. El saldo se ve en settings.aws.com -> Facturacion.

## 16. Pendientes por confirmar

1. Francisco, tienes Telegram en tu celular o tendras que usar Telegram Web desde las PC ajenas?
2. Las defensas son en un salon con PC o con la PC de Wendy? Cambia quien abre Grafana.
3. El docente acepta HS256 para el JWT o exige RS256?
