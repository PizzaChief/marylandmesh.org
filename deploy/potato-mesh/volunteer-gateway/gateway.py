#!/usr/bin/env python3
"""Small bearer-token gateway for PotatoMesh ingestion writes."""
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

DB_PATH = os.environ.get("DATABASE_PATH", "/data/credentials.sqlite3")
UPSTREAM = os.environ.get("UPSTREAM_URL", "http://web:41447").rstrip("/")
MASTER = os.environ.get("UPSTREAM_API_TOKEN", "")
MAX_BODY = int(os.environ.get("MAX_BODY_BYTES", "5242880"))
ALLOWED_PATHS = {
    "/api/nodes",
    "/api/positions",
    "/api/telemetry",
    "/api/messages",
    "/api/neighbors",
    "/api/traces",
    "/api/waypoints",
    "/api/ingestors",
}


def connect():
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.execute("CREATE TABLE IF NOT EXISTS credentials (id TEXT PRIMARY KEY, label TEXT NOT NULL, digest TEXT NOT NULL UNIQUE, created_at INTEGER NOT NULL, revoked_at INTEGER)")
    return db


def key_digest(raw):
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def admin():
    if len(sys.argv) < 2 or sys.argv[1] not in {"issue", "revoke", "list"}:
        print("Usage: gateway.py issue LABEL | revoke ID | list", file=sys.stderr)
        return 2
    action = sys.argv[1]
    db = connect()
    if action == "issue":
        if len(sys.argv) != 3 or not sys.argv[2].strip():
            print("Provide a non-empty volunteer label.", file=sys.stderr)
            return 2
        ident = secrets.token_hex(6)
        raw = "mmv_" + secrets.token_urlsafe(32)
        db.execute("INSERT INTO credentials VALUES (?, ?, ?, ?, NULL)", (ident, sys.argv[2].strip(), key_digest(raw), int(time.time())))
        db.commit()
        print(f"Credential ID: {ident}\nVolunteer token (shown once): {raw}")
    elif action == "revoke":
        if len(sys.argv) != 3:
            print("Provide the credential ID.", file=sys.stderr)
            return 2
        cur = db.execute("UPDATE credentials SET revoked_at=? WHERE id=? AND revoked_at IS NULL", (int(time.time()), sys.argv[2]))
        db.commit()
        print("Revoked." if cur.rowcount else "No active credential with that ID.")
    else:
        for row in db.execute("SELECT id,label,created_at,revoked_at FROM credentials ORDER BY created_at"):
            print(json.dumps({"id": row[0], "label": row[1], "created_at": row[2], "revoked": row[3] is not None}))
    db.close()
    return 0


class Handler(BaseHTTPRequestHandler):
    server_version = "MarylandMeshGateway/1.0"

    def log_message(self, fmt, *args):
        # Never log authorization headers, bodies, or query strings.
        print(f"{self.log_date_time_string()} {self.command} {self.path.split('?')[0]} {args[1] if len(args) > 1 else ''}")

    def do_GET(self):
        if self.path.split("?", 1)[0] == "/health":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok\n")
        else:
            self.send_error(404)

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if path not in ALLOWED_PATHS:
            self.send_error(404)
            return
        auth = self.headers.get("Authorization", "")
        if not auth.startswith("Bearer ") or not auth[7:]:
            self.send_error(401)
            return
        try:
            digest = key_digest(auth[7:])
            db = connect()
            row = db.execute("SELECT digest FROM credentials WHERE digest=? AND revoked_at IS NULL", (digest,)).fetchone()
            db.close()
        except sqlite3.Error:
            self.send_error(503)
            return
        if not row or not hmac.compare_digest(row[0], digest):
            self.send_error(401)
            return
        try:
            length = int(self.headers.get("Content-Length", "-1"))
        except ValueError:
            length = -1
        if length < 0 or length > MAX_BODY:
            self.send_error(413 if length > MAX_BODY else 400)
            return
        body = self.rfile.read(length)
        if len(body) != length:
            self.send_error(400)
            return
        req = Request(UPSTREAM + path, data=body, method="POST", headers={
            "Authorization": "Bearer " + MASTER,
            "Content-Type": self.headers.get("Content-Type", "application/json"),
            "Content-Length": str(length),
        })
        try:
            with urlopen(req, timeout=15) as response:
                payload = response.read(MAX_BODY)
                self.send_response(response.status)
                self.send_header("Content-Type", response.headers.get("Content-Type", "application/json"))
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
        except HTTPError as exc:
            self.send_error(exc.code)
        except (URLError, TimeoutError, OSError):
            self.send_error(502)


if __name__ == "__main__" and len(sys.argv) > 1:
    raise SystemExit(admin())
if __name__ == "__main__":
    if not MASTER:
        raise SystemExit("UPSTREAM_API_TOKEN must be set")
    connect().close()
    ThreadingHTTPServer(("0.0.0.0", 41448), Handler).serve_forever()
