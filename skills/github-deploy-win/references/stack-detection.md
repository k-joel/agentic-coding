# Stack detection, Dockerfile, ports, healthcheck, and output volume rules

Use these deterministic rules when inspecting a repository before generating `deploy/` files and `.github/workflows/deploy.yml`.

## 1. Precedence order

Inspect the repository root (and one level deep, such as `app/`, `src/`, `server/`, `backend/`) in this order:

1. **Existing `deploy/compose.deploy.yml`:** If already present from a previous run, preserve user customizations (ports, volumes, project name) unless broken or explicitly asked to regenerate.
2. **Existing `Dockerfile`:** Inspect before generating a new one.
   - Check whether the `Dockerfile` actually builds the web app. Watch out for tutorial/monorepo traps such as upstream `docker/getting-started`, whose root `Dockerfile` builds a Python/MkDocs docs site while the real Node app lives in `app/`.
   - Check base image health: reject or warn on EOL bases (for example `node:12`, `node:18`, Debian `stretch`), and prefer `deploy/Dockerfile` if the root `Dockerfile` targets docs or fails on modern runtimes.
   - If a valid app `Dockerfile` exists at the repo root, reference it from `deploy/compose.deploy.yml` with `context: ..` and `dockerfile: Dockerfile`. Do not overwrite an existing working `Dockerfile`; if mounted volumes need an ownership fix for its `USER`, use the derived wrapper described in section 4.
3. **No usable app `Dockerfile`:** Detect the stack below and write `deploy/Dockerfile` from the matching template in `assets/deploy/`.

---

## 2. Stack detection rules

### Node.js (`package.json`)

Detected when `package.json` exists at `.` or `./app/` (or `./server/`, `./backend/`).

- **Base image:** Use `node:24-bookworm-slim` (LTS through April 2028).
  - Why not `node:latest`: floating tags break unexpectedly across major Node releases.
  - Why not `node:24-alpine`: native addons such as `sqlite3` have patchy musl prebuilds and fall back to slow/flaky source compiles; `bookworm-slim` uses glibc and has reliable prebuilds.
- **Package manager and lockfile:**
  - Never assume `yarn` is present in modern Node images (Corepack is being removed in Node 25+).
  - If `package-lock.json` exists, use `npm ci --omit=dev && npm cache clean --force`.
  - Otherwise (including repos with only `yarn.lock`), copy `package.json` (and `package-lock.json` if present) and run `npm install --omit=dev --no-audit --no-fund && npm cache clean --force`.
- **Native build toolchain stage:**
  - Check `dependencies` in `package.json` for native or compiled packages (`sqlite3`, `better-sqlite3`, `bcrypt`, `sharp`, `canvas`, `node-gyp`).
  - When present, use a multi-stage build: install `python3 make g++` in a `deps` stage with `--no-install-recommends`, install `node_modules`, and copy only `node_modules` into the clean runtime stage.
- **Framework nuances:**
  - **Standard Node backend** (Express, Fastify, Koa, NestJS, raw `http`): run `npm run build` if a `build` script exists (for TypeScript/Nest), then `CMD` matching `scripts.start` or `main` (for example `["node", "src/index.js"]`).
  - **Next.js / Nuxt / Remix:** run `npm run build` in a build stage; if `next.config.*` sets `output: "standalone"`, copy `.next/standalone` and `.next/static`; otherwise run `npm run start` (`npx next start -H 0.0.0.0 -p <container-port>`).
  - **SPA frontend build (Vite, Create React App) with no backend server:** build in Node (`npm run build`), then copy `dist/` or `build/` into `nginxinc/nginx-unprivileged:alpine` serving on port `8080` with SPA fallback (`try_files $uri $uri/ /index.html;`).
- **Non-root user:** `node:24-bookworm-slim` includes the `node` user (`uid 1000`, `gid 1000`). Always set `USER node` after creating and `chown`ing output folders.

### Python (`pyproject.toml`, `requirements.txt`, `Pipfile`)

Detected when Python dependency manifests exist without a Node backend.

- **Base image:** `python:3.12-slim` with `ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1`.
- **Dependency install:**
  - If `uv.lock` + `pyproject.toml`: install `uv` and export a frozen requirements file (`uv export --frozen --no-dev -o requirements.txt`), then `pip install --no-cache-dir -r requirements.txt`.
  - If `pyproject.toml` only: either export/install dependencies only, or copy the full source before `pip install --no-cache-dir .` so the build backend can see package sources.
  - If `requirements.txt`: `pip install --no-cache-dir -r requirements.txt`.
- **Entrypoint detection:**
  - FastAPI / Starlette (`fastapi` in deps): `uvicorn <module>:app --host 0.0.0.0 --port <container-port>` (default `8000`).
  - Flask (`flask` in deps): `gunicorn -b 0.0.0.0:<container-port> <module>:app` if `gunicorn` is installed, else `python -m flask run --host=0.0.0.0 --port=<container-port>` (default `5000`).
  - Django (`manage.py` present): `gunicorn -b 0.0.0.0:<container-port> <project>.wsgi:application` (default `8000`), checking for `db.sqlite3` or `MEDIA_ROOT` for persistent volumes.
- **Non-root user:** Create dedicated user `appuser` (`useradd -r -u 1000 -m appuser`) and switch to `USER appuser`.

### Static site (`index.html`, no backend)

Detected when `index.html` (or `public/index.html`, `dist/index.html`) exists and no server runtime manifest is present.

- **Base image:** `nginxinc/nginx-unprivileged:alpine` (runs as non-root `nginx` user on port `8080`).
- **Port:** `<container-port>` = `8080` (align the Cloudflare Tunnel public hostname to `<host-port>`; if the tunnel already targets `3000`, set `<host-port>` to `3000` so Compose maps `"127.0.0.1:<host-port>:<container-port>"`).

---

## 3. Port detection and host binding

Determine the container listen port in this order:

1. `EXPOSE <container-port>` in an existing `Dockerfile`.
2. Explicit port constants or env fallbacks in source code:
   - `process.env.PORT || 3000`, `.listen(3000)`
   - `uvicorn` / `gunicorn` `--port` / `-b` flags
   - `app.run(..., port=...)`
3. Stack default (`3000` for Node, `8000` for FastAPI/Django, `5000` for Flask, `8080` for unprivileged Nginx).

**Host port mapping rule:**
- Check what port the user's Cloudflare Tunnel Public Hostname routes to (conventionally `3000` unless specified otherwise); this is `<host-port>`.
- In `deploy/compose.deploy.yml`, always bind **loopback only**:
  ```yaml
  ports:
    - "127.0.0.1:<host-port>:<container-port>"
  ```
- Never publish `<host-port>:<container-port>` on all interfaces (`0.0.0.0`). Only `cloudflared` on the host needs to reach it.
- Always ensure the app inside the container binds `0.0.0.0` (not `127.0.0.1` inside the container namespace), otherwise Docker port forwarding cannot reach it.

---

## 4. Persistent output and data folder detection

Before generating `Dockerfile` and `compose.deploy.yml`, scan the codebase to find every directory where the application writes files that must survive container rebuilds and recreations.

### What to search for

1. **Database file paths:**
   - SQLite libraries (`sqlite3`, `better-sqlite3`, `prisma`, `drizzle`, `sequelize`, `typeorm`, `knex`, `sqlite:///...` in Python).
   - Hardcoded paths such as `/etc/todos`, `/data`, `/var/lib/...`, `./data/*.db`, `./db.sqlite3`, or `path.join(__dirname, ...)`.
   - Environment variable defaults such as `SQLITE_DB`, `DB_PATH`, `DATABASE_URL` (`file:...`).
2. **User uploads, generated assets, and exports:**
   - Upload middleware (`multer({ dest: ... })`, `formidable`, `busboy`, `fastapi.UploadFile`, Django `MEDIA_ROOT`).
   - Direct filesystem writes (`fs.writeFile`, `fs.createWriteStream`, `fs.mkdirSync`, Python `open(..., "w")`, `Path(...).write_bytes`).
   - Output/storage directories (`./uploads`, `./storage`, `./output`, `./out`, `./media`, `./public/uploads`, `OUTPUT_DIR`, `DATA_DIR`, `STORAGE_PATH`).
3. **Existing Docker clues:**
   - `VOLUME [...]` instructions in an existing `Dockerfile`.
   - `volumes:` entries in an existing `docker-compose.yml`.

### How to map detected output folders

1. **Skip non-persistent folders:** Do not create volumes for build/ephemeral artifacts like `node_modules`, `.next/cache`, `__pycache__`, or `/tmp` scratch files.
2. **Resolve container paths to absolute paths:**
   - If code writes to `/etc/todos/todo.db`, mount the directory `/etc/todos`.
   - If code writes to `./uploads` relative to `WORKDIR /app`, mount `/app/uploads`.
   - Never mount an individual file that might not exist yet when using a named volume; always mount its **parent directory**.
3. **Assign clean volume names and pin Compose project name:**
   - Use short volume keys in `deploy/compose.deploy.yml` (for example `todos`, `data`, `uploads`, `media`):
     ```yaml
     name: <project-name>

     services:
       app:
         ...
         volumes:
           - todos:/etc/todos

     volumes:
       todos:
     ```
   - Because `name: <project-name>` is pinned, Docker creates `<project-name>_<vol-name>` consistently across CI and manual runs.
4. **Enforce ownership before `USER`:**
   - Docker populates a brand-new named volume with the directory permissions present in the image at that path.
   - For a generated `deploy/Dockerfile`, always include:
     ```dockerfile
     RUN mkdir -p <container-abs-path> && chown -R <app-user>:<app-group> <container-abs-path>
     ```
     **before** the `USER <app-user>` instruction. Without this, the non-root process fails with `EACCES` or `SQLITE_CANTOPEN` when writing to the volume.
   - When reusing an existing app `Dockerfile`, verify that its `USER` can write every mounted path. If it cannot, add a small derived `deploy/Dockerfile` that extends the existing image (build the existing Dockerfile as an intermediate image or copy its stages) and applies the same `mkdir`/`chown` fix before `USER`; never overwrite the root `Dockerfile`.
5. **Use named volumes, never Windows host bind mounts:**
   - On Docker Desktop (WSL 2), named volumes live inside the WSL 2 `ext4` filesystem, where POSIX file locking and permissions work properly for SQLite and Node/Python apps. Windows bind mounts (`C:\...`) cross the `9P`/`drvfs` boundary and break file locking and Unix permissions.
6. **If the app is stateless:**
   - If scanning confirms zero persistent writes (no embedded DB, no uploads, no output directory), omit `volumes:` and note `"Stateless app detected; no persistent volumes mounted"` in the setup summary.

---

## 5. Healthcheck detection rules

1. Search route definitions (`routes/`, `app.get(`, `@app.get(`, `urls.py`) for a lightweight `GET` endpoint that returns `200` without auth or side effects, in priority order:
   1. `/health`, `/healthz`, `/ready`, `/api/health`
   2. A read-only collection endpoint (for example `GET /items`, `GET /api/users`)
   3. `/` (root HTML)
2. Write the `HEALTHCHECK` using the container's built-in runtime so `curl`/`wget` do not need to be installed:
   - **Node 24:**
     ```dockerfile
     HEALTHCHECK --interval=30s --timeout=3s --start-period=15s --retries=3 \
       CMD node -e "fetch('http://127.0.0.1:<container-port><health-path>').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"
     ```
   - **Python 3.12:**
     ```dockerfile
     HEALTHCHECK --interval=30s --timeout=3s --start-period=15s --retries=3 \
       CMD python -c "import urllib.request,sys; r=urllib.request.urlopen('http://127.0.0.1:<container-port><health-path>',timeout=2); sys.exit(0 if 200<=r.status<400 else 1)"
     ```
   - **Nginx static (`nginx-unprivileged`):**
     ```dockerfile
     HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
       CMD wget -q -O /dev/null http://127.0.0.1:<container-port><health-path> || exit 1
     ```
3. Pass the same `<host-port>` and `<health-path>` to `deploy/scripts/smoke-test.ps1` in CI.

---

## 6. `.dockerignore` and Compose baseline

Copy `assets/deploy/.dockerignore.tmpl` to the **build-context root**—by default the repository root `.dockerignore` (Docker reads `.dockerignore` from the `build.context` directory with both the classic builder and BuildKit). If a root `.dockerignore` already exists, preserve its entries and merge in any missing template lines instead of overwriting it. `deploy/Dockerfile.dockerignore` is a BuildKit-only alternative; `deploy/.dockerignore` is not read when `build.context` is `..`.

**Critical context rule:** When `deploy/compose.deploy.yml` sets `build.context: ..` and `dockerfile: deploy/Dockerfile`, place `.dockerignore` at the repository root (or create `deploy/Dockerfile.dockerignore` for BuildKit) so `.git`, `.github`, `node_modules`, `deploy` (including `deploy/scripts`), and `*.md` are excluded from the build context.

Every `deploy/compose.deploy.yml` must also pin:
- `name: <project-name>`
- `image: <project-name>:local`
- `container_name: <project-name>`
- `restart: unless-stopped`
- `logging:` with `driver: json-file`, `max-size: "10m"`, `max-file: "3"`
