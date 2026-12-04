# Maryland Mesh Monitor deployment

This runs the upstream PotatoMesh dashboard as a separate service from the
GitHub Pages website. It includes the full map, node list, node details,
telemetry, activity views, and API. The image is pinned to the upstream v1.0.0
release; PotatoMesh is Apache-2.0 licensed.

## Server setup

1. Use a Linux host with Docker Compose. Create DNS for
   `monitor.marylandmesh.org` pointing to that host.
2. Copy this directory to the host, copy `.env.example` to `.env`, and replace
   `API_TOKEN` with a unique secret. Do not commit `.env` or share the token in
   the public website repository.
3. Configure the host's existing HTTPS reverse proxy to send
   `monitor.marylandmesh.org` to `127.0.0.1:41447`. The service binds only to
   localhost so the proxy can terminate TLS.
4. Start the dashboard with `docker compose up -d`.

The dashboard can run before a radio ingestor is connected. It will show the
map and dashboard shell while waiting for node reports.

## Optional Meshtastic ingestor

To collect data from a node that exposes a reachable TCP API, set `CONNECTION`
in `.env` to its address (for example `192.168.1.20:4403`) and start with
`docker compose --profile ingestor up -d`. The ingestor connects to the node
and sends data to the web service using the private API token. The ingestor is
receive-only by default. The included profile does not pass radio transmissions
through to the mesh.

Additional volunteer ingestors can run separately and point at the same
dashboard API, but each needs secure access to the API token. For a public
volunteer program, plan separate credentials or another ingestion gateway
before distributing a shared token broadly.

## Optional volunteer authentication gateway

The `volunteer-gateway` Compose profile adds a separate service on
`127.0.0.1:41448`. It accepts individual volunteer bearer credentials and
forwards only the PotatoMesh ingestion `POST` routes (`/api/nodes`,
`/api/positions`, `/api/telemetry`, `/api/messages`, `/api/neighbors`,
`/api/traces`, `/api/waypoints`, and `/api/ingestors`) to the web service,
replacing the volunteer token with the server-side `API_TOKEN`. It does not
modify the existing web service or ingestor profile. The upstream write routes
and bearer-token contract are documented in the upstream
[PotatoMesh API documentation](https://github.com/l5yth/potato-mesh).

To build and start the gateway after reviewing the host's reverse proxy:

1. Copy `volunteer-gateway/` with this deployment directory.
2. Start it with `docker compose --profile volunteer-gateway up -d volunteer-gateway`.
3. Add a dedicated HTTPS hostname such as `ingest.marylandmesh.org` to the
   existing reverse proxy and route it to `127.0.0.1:41448`. Restrict this
   hostname to the gateway. The supplied repository does not contain the
   reverse-proxy or Cloudflare configuration, so apply the matching route in
   the actual host configuration before issuing credentials.
4. Issue a credential with
   `docker compose --profile volunteer-gateway exec volunteer-gateway python /app/gateway.py issue "Observer label"`.
   The token is printed once. Deliver it privately to that volunteer.
5. Revoke a credential with
   `docker compose --profile volunteer-gateway exec volunteer-gateway python /app/gateway.py revoke CREDENTIAL_ID`.
   List credential IDs, labels, and status with
   `docker compose --profile volunteer-gateway exec volunteer-gateway python /app/gateway.py list`.

The gateway stores only SHA-256 digests of random individual tokens in the
`volunteer_gateway_data` volume. Back up that volume as part of service
operations. Do not route the volunteer hostname to the dashboard, publish
port 41448 directly, or include `.env`/the master token in a volunteer package.
This is an opt-in local implementation; validate it in staging before exposing
the hostname publicly.

## Website link

The MarylandMesh website links its map and coverage navigation to
`https://monitor.marylandmesh.org/`, which is the active dashboard. Keep its
DNS and HTTPS endpoint available when changing the monitor deployment.
