
# LTLf2DFA Website

Web interface for [LTLf2DFA](https://github.com/whitemech/LTLf2DFA), a tool for translating Linear Temporal Logic on Finite Traces (LTLf) and Pure-Past LTL (PPLTL) formulas into Deterministic Finite Automata (DFA).

The application is available at:

**https://ltlf2dfa.diag.uniroma1.it**

## Architecture

The application is deployed using Docker Compose with two services:

- **Web:** Flask and Gunicorn, running LTLf2DFA, MONA, and Graphviz.
- **Caddy:** HTTPS reverse proxy with automatic Let's Encrypt certificate management.

All application dependencies are included in the Docker image.

The host only requires Docker Engine and Docker Compose.

## Requirements

For deployment:

- Linux x86-64
- Docker Engine
- Docker Compose v2

For local Python development:

- Python 3.11
- [uv](https://docs.astral.sh/uv/)

MONA and Graphviz are installed automatically inside the Docker image.

## Local development

Install Python dependencies:

```bash
uv sync --locked
```

Start the Flask development server:

```bash
uv run flask --app ltlf2dfa_web run --debug
```

The development server is available at:

http://127.0.0.1:5000

MONA and Graphviz must also be installed locally to execute conversions outside Docker.

Alternatively, use Docker to run the complete application environment.

## Build and test

Build the application image:

```bash
docker compose build web
```

Run the automated tests:

```bash
docker compose run --rm --no-deps web \
  python -m unittest discover -s tests -v
```

The tests verify the Flask endpoints and the LTLf/PPLTL conversion pipeline, including MONA and Graphviz.

GitHub Actions automatically executes the build and tests on pushes and pull requests.

## Deployment

The production environment runs on Ubuntu Server 26.04 LTS.

Clone the repository:

```bash
git clone https://github.com/francescofuggitti/LTLf2DFA_website.git
cd LTLf2DFA_website
```

Build the application:

```bash
sudo docker compose build web
```

Start the application without the public reverse proxy:

```bash
sudo docker compose up -d web
```

Check its status:

```bash
sudo docker compose ps
sudo docker compose logs --tail=100 web
```

The application listens on port 8000 inside the Docker network and is not published directly on the host.

### Enable HTTPS

The production reverse proxy is enabled through the `production` Compose profile.

```bash
sudo docker compose --profile production up -d
```

Caddy serves:

https://ltlf2dfa.diag.uniroma1.it

HTTPS certificates are obtained and renewed automatically through Let's Encrypt.

The deployment uses the ACME TLS-ALPN challenge, requiring:

- A public DNS record pointing to the server.
- Inbound TCP port 443 reachable from the Internet.
- Outbound connectivity to the ACME certificate authority.

Port 80 is not required and HTTP-to-HTTPS redirects are disabled.

Caddy stores certificates and related state in the persistent `caddy_data` Docker volume.

**Do not delete this volume during routine maintenance.**

## Updating the application

Deployment is manual. GitHub Actions validates changes but does not deploy them automatically.

On the server:

```bash
cd ~/LTLf2DFA_website
git pull --ff-only
sudo docker compose build web
sudo docker compose up -d --no-deps web
```

Check the application logs:

```bash
sudo docker compose logs --tail=100 web
```

Changes to the Caddy configuration can be applied with:

```bash
sudo docker compose --profile production up -d --no-deps caddy
```

## Operations

Show running containers:

```bash
sudo docker compose ps
```

Follow application logs:

```bash
sudo docker compose logs -f web
```

Follow reverse proxy logs:

```bash
sudo docker compose logs -f caddy
```

Monitor resource usage:

```bash
sudo docker stats
```

Restart the application:

```bash
sudo docker compose restart web
```

Stop the application:

```bash
sudo docker compose stop web
```

## Security and resource limits

The application:

- Runs as a non-root user inside the container.
- Executes conversions in isolated Python subprocesses.
- Uses separate temporary directories for MONA.
- Applies execution timeouts to MONA and Graphviz.
- Limits HTTP request size.
- Applies container CPU, memory, and process limits.
- Does not expose Gunicorn directly to the Internet.

Only Caddy publishes a port on the host.

Complex formulas may require significant computational resources. Resource limits and timeouts protect the host from excessively long conversions.

## Dependencies

Python dependencies are managed through:

- `pyproject.toml`
- `uv.lock`

System dependencies such as MONA and Graphviz are installed through the Dockerfile.

To update Python dependencies:

```bash
uv lock --upgrade
uv sync
```

After updating, rebuild the Docker image and run the automated tests before deployment.

## License

See the repository license, if provided.
