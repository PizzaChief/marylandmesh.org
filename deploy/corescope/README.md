# Maryland MeshCore map

This is a separate CoreScope deployment for MeshCore. It has its own SQLite
storage and MQTT broker; it does not share or change the Meshtastic Potato Mesh
deployment.

## Address and reverse proxy

The intended public address is <https://meshcore.marylandmesh.org>. Add a DNS
record and a route in the host's existing reverse proxy or Cloudflare Tunnel to
`http://127.0.0.1:41449`. This package does not change DNS, tunnel settings, or
the live host. Keep MQTT private: port 41883 is published only on localhost and
must not be routed publicly.

## Start CoreScope

From this directory on the deployment host:

```sh
docker compose pull
docker compose up -d
docker compose logs -f corescope
```

The local web interface is `http://127.0.0.1:41449`. Its persistent database
and other generated files are in `data/`, which is excluded from Git.

## Send MeshCore observations

The live map currently has no data. It needs a MeshCore observer to publish packets; launching CoreScope alone
will show an empty map. CoreScope's upstream setup uses an observer radio built
with `MESH_PACKET_LOGGING=1`, connected by USB to a host running
[meshcoretomqtt](https://github.com/Cisien/meshcoretomqtt). Configure that
publisher to use the local broker at `mqtt://127.0.0.1:41883` and the IATA
region `BWI`. It should publish packet topics in the form
`meshcore/BWI/<observer-public-key>/packets`.

No channel secrets, radio keys, or broker credentials belong in this repository.
The broker is deliberately exposed only to the same host. If the observer bridge
runs on another machine, use a private network/VPN path and add authentication
and TLS before changing the bind address; do not expose port 1883 to the public
internet.

Upstream project: <https://github.com/Kpa-clawbot/CoreScope>.
