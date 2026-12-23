"""Чтение тех же запросов PromQL, что и на дашборде, через локальную Grafana."""
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import ProxyHandler, build_opener

BASE = "http://127.0.0.1:13000"
DASHBOARD = BASE + "/d/mai-ebpf/magazin-http-metriki-ebpf"
PANELS = json.loads(Path("monitoring/shop.json").read_text())["panels"]
LOCAL = build_opener(ProxyHandler({}))


def get(path):
    with LOCAL.open(BASE + path, timeout=6) as response:
        return json.load(response)


def query(expr, timestamp=None):
    args = {"query": expr}
    if timestamp is not None:
        args["time"] = timestamp
    path = "/api/datasources/proxy/uid/prom/api/v1/query?"
    return get(path + urlencode(args))["data"]["result"]


def panel(number, timestamp=None):
    expr = PANELS[number - 1]["targets"][0]["expr"]
    return query(expr, timestamp)
