# marylandmesh.org
Maryland Mesh — A community resource for Meshtastic, LoRa, node configuration, and local mesh networking.

## Maryland network monitor

The active Maryland live map, node list, and network activity are provided by
[`monitor.marylandmesh.org`](https://monitor.marylandmesh.org/). The homepage
links directly to that dashboard; the static Leaflet prototype and its local
`nodes.json` data file have been retired.

The dashboard deployment package is in `deploy/potato-mesh/`. It uses the
upstream PotatoMesh web and ingestor images. Review the deployment notes there
for service and ingestor setup.

## MeshCore

The live Maryland MeshCore map is at
[`meshcore.marylandmesh.org`](https://meshcore.marylandmesh.org/#/map), powered by
CoreScope. Its standalone deployment files are in `deploy/corescope/`; it has
an independent database and MQTT broker, separate from Potato Mesh. The public
map needs an observer radio and `meshcoretomqtt` publishing packet data to the
local broker. See `deploy/corescope/README.md` for setup and reverse-proxy
requirements. MeshCore uses its own firmware, apps, and network; see
https://meshcore.io/docs for current setup information.
