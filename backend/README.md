# Authentication setup

FastAPI provides authentication primitives, but not a complete Laravel-style
authentication system. This app uses database-backed sessions. Login verifies
an Argon2 password hash, stores a hash of a random session token in MySQL, and
sends the token in an HttpOnly, SameSite=Strict cookie. Sessions expire after
12 hours and logout revokes the session. There is no signup endpoint.

## Local development

1. Make sure the root `.env` contains `MYSQL_PASSWORD` and
   `MYSQL_ROOT_PASSWORD`, matching the MySQL container's existing credentials.
   The backend reads the same `MYSQL_PASSWORD`; never commit `.env`.
2. From the repository root, start the database:

   ```sh
   docker compose -f composer.yaml up -d
   ```

3. Install dependencies, create the tables, and manually create a user:

   ```sh
   cd backend
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   python -m scripts.manage init-db
   python -m scripts.manage create-user admin
   uvicorn main:app --reload
   ```

   The user-creation command prompts for a password without displaying it.
   `init-db` creates missing tables; it is not a migration tool and will not
   update existing tables.
4. In another terminal, run `cd frontend && npm install && npm run dev`.
   Visit `http://localhost:5173/admin/` and log in.

The backend defaults to the database settings in `composer.yaml`. Override
`MYSQL_USER`, `MYSQL_DATABASE`, `MYSQL_HOST`, or `MYSQL_PORT` in the
environment or root `.env` if needed. The backend runs on the host, so the
default database host is `127.0.0.1`.

The Vite development proxy forwards `/api` requests to FastAPI. The Vue
navigation guard redirects unauthenticated visitors, but protection is
enforced by the `current_user` FastAPI dependency on the elements router.
Apply it to any other API routes that require authentication.

The element create and update endpoints accept JSON request bodies, for example
`{"name": "Example", "description": "Optional description"}`. The name is
required (maximum 100 characters); the description is optional (maximum 255
characters). Update uses the same fields; omitting the description clears it.

## Deployment

Serve the frontend and API on the same HTTPS origin, set
`AUTH_COOKIE_SECURE=true`, and set `AUTH_ALLOWED_ORIGINS` to a comma-separated
list of exact browser origins (for example `https://example.com`). Unsafe API
requests must include a matching `Origin` header; this protects cookie-based
requests against cross-origin form submissions. Configure the reverse proxy to
serve the Vue app for client-side routes and forward `/api` to FastAPI.

This is a basic starting point, not a complete production authentication
system. Add login rate limiting, appropriate password policies and account
management, database migrations, monitoring, and security review before
exposing it publicly.

Run the backend tests with `cd backend && python -m pytest`.
