# Deploying

One process: `uv run threedee serve` (FastAPI plus the built React app). [deploy/threedee.service](../deploy/threedee.service) is a systemd user-unit example.

1. Build the web app once per checkout: `cd web && npm ci && npm run build` (writes into `src/threedee/server/static/`).
2. `uv sync --locked --no-dev` installs the runtime dependencies only.
3. Choose where things go. Model files are always in the app's home, `~/.threedee/` (move it with `THREEDEE_HOME`). Records go to a SQLite file there too, unless the service is given `THREEDEE_DATABASE_URL` (or `STRATA_DB_URL`) and `STRATA_DB_LIVE=1` from an environment file only its user can read; strata-python's README ("Database") has the rest. The schema is migrated when the server first needs it.
4. Fill the library with the same environment: `uv run --locked --no-dev threedee import`. Run it again after an update that changes a pack. Our own models are not fetched: build them ([made/README.md](../made/README.md)) and run `threedee import made --folder <build>`. Then `threedee taxonomy load`, once strata-taxonomy is running, for the meanings and names the other apps use.
5. Start `uv run --locked --no-dev threedee serve --host 127.0.0.1 --port <port>`. In a service, give uv's full path: systemd does not search `~/.local/bin`.
6. Put a reverse proxy in front if you want TLS or a shared hostname. A path prefix (`/<prefix>/`) needs no configuration ("Reverse-proxy support" in [AGENTS.md](../AGENTS.md)); forward the prefix-stripped path. There is no login: anyone who can reach the server can approve and reject.
7. Check `GET /api/health`, and compare its `commit` with the checkout's (`git rev-parse HEAD`): a port that answers is not proof the right app is running.

Back up the database. The model files can be fetched again with `threedee import`, except those a pack has since replaced.
