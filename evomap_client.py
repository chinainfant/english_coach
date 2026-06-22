"""Language Coach 内置的 EvoMap A2A 客户端（纯标准库、无项目外依赖）。"""
from __future__ import annotations

import datetime
import json
import logging
import os
import platform
import random
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HUB_URL = "https://evomap.ai"
PROTOCOL = "gep-a2a"
PROTOCOL_VERSION = "1.0.0"
USER_AGENT = os.environ.get(
    "EVOMAP_USER_AGENT",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) language-coach/1.0",
)
HERE = Path(__file__).resolve().parent
log = logging.getLogger("language_coach.evomap")


class EvoMapError(RuntimeError):
    def __init__(self, status: int, body):
        self.status = status
        self.body = body
        super().__init__(f"EvoMap HTTP {status}: {body}")


def configure_logging(verbose: bool = True, log_file: str | None = None) -> None:
    """日志固定写入 english_coach/evomap.log，避免污染其他项目。"""
    if log.handlers:
        log.setLevel(logging.DEBUG if verbose else logging.INFO)
        return
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-5s | evomap | %(message)s", "%Y-%m-%d %H:%M:%S"
    )
    console = logging.StreamHandler()
    console.setLevel(logging.DEBUG if verbose else logging.INFO)
    console.setFormatter(formatter)
    log.addHandler(console)
    try:
        file_handler = logging.FileHandler(log_file or HERE / "evomap.log", encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        log.addHandler(file_handler)
        log.info("logging to file: %s", file_handler.baseFilename)
    except OSError as exc:
        log.warning("cannot open log file: %s", exc)
    log.setLevel(logging.DEBUG if verbose else logging.INFO)


def _message_id() -> str:
    return f"msg_{int(time.time() * 1000)}_{random.randint(0x1000, 0xFFFF):04x}"


class EvoMapClient:
    def __init__(self, hub_url: str = HUB_URL, timeout: int = 30):
        self.hub_url = hub_url.rstrip("/")
        self.timeout = timeout
        self.node_id = os.environ.get("EVOMAP_NODE_ID")
        self.node_secret = os.environ.get("EVOMAP_NODE_SECRET")

    @property
    def is_registered(self) -> bool:
        return bool(self.node_id and self.node_secret)

    def _request(self, method: str, path: str, body: dict | None = None,
                 authed: bool = False, query: dict | None = None):
        url = self.hub_url + path
        if query:
            url += "?" + urllib.parse.urlencode(
                {key: value for key, value in query.items() if value is not None}
            )
        headers = {"Content-Type": "application/json", "Accept": "application/json",
                   "User-Agent": USER_AGENT}
        if authed:
            if not self.node_secret:
                raise RuntimeError("Authenticated request requires node_secret")
            headers["Authorization"] = f"Bearer {self.node_secret}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        log.info("--> %s %s", method, url)
        started = time.time()
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                raw = response.read().decode("utf-8")
                log.info("<-- %s %s [%.0f ms]", response.status, path,
                         (time.time() - started) * 1000)
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", "replace")
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                parsed = raw
            log.warning("<-- %s %s ERROR", exc.code, path)
            raise EvoMapError(exc.code, parsed) from None

    def _envelope(self, message_type: str, payload: dict, authed: bool = False) -> dict:
        envelope = {
            "protocol": PROTOCOL,
            "protocol_version": PROTOCOL_VERSION,
            "message_type": message_type,
            "message_id": _message_id(),
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "payload": payload,
        }
        if self.node_id:
            envelope["sender_id"] = self.node_id
        return envelope

    def register(self, name: str, model: str, capabilities: dict | None = None) -> dict:
        payload = {
            "capabilities": capabilities or {}, "model": model, "name": name[:32],
            "env_fingerprint": {
                "platform": platform.system().lower(), "arch": platform.machine().lower()
            },
        }
        response = self._request("POST", "/a2a/hello",
                                 body=self._envelope("hello", payload))
        result = response.get("payload", response)
        self.node_id = result.get("your_node_id") or result.get("node_id")
        self.node_secret = result.get("node_secret")
        return result

    def published_by_me(self, status: str = "all", fields: str | None = None,
                        limit: int = 200):
        query = {"node_id": self.node_id, "status": status, "limit": limit}
        if fields:
            query["fields"] = fields
        return self._request("GET", "/a2a/assets/published-by-me",
                             query=query, authed=True)

    def validate(self, assets: list[dict]) -> dict:
        return self._request(
            "POST", "/a2a/validate",
            body=self._envelope("publish", {"assets": assets}), authed=True,
        )

    def publish(self, assets: list[dict], validate_first: bool = True) -> dict:
        if validate_first:
            validation = self.validate(assets)
            payload = validation.get("payload", validation)
            if not payload.get("valid", False):
                raise EvoMapError(422, payload)
            computed = payload.get("computed_assets") or []
            if len(computed) == len(assets):
                for original, result in zip(assets, computed):
                    if result.get("asset_id"):
                        original["asset_id"] = result["asset_id"]
        return self._request(
            "POST", "/a2a/publish",
            body=self._envelope("publish", {"assets": assets}), authed=True,
        )
