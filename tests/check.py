"""Дымовая проверка всей цепочки, включая свежесть счётчиков eBPF."""
import json
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import URLError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from metrics import DASHBOARD, get, panel, query

# Запросы идут через DNS Kubernetes. Для теста не требуется открывать порты приложения.
client = """
import httpx
with httpx.Client(base_url='http://gateway:8000', trust_env=False) as c:
    for mode, expected in [('normal',200), ('slow',200), ('error',503)]:
        r = c.get('/checkout/1', params={'mode': mode})
        assert r.status_code == expected, (mode, r.status_code, r.text)
        if expected == 200:
            data = r.json()
            assert data['order']['user_id'] == data['customer']['id'] == 1
        if mode == 'slow':
            assert r.elapsed.total_seconds() >= .44
"""
test = ["scripts/k", "-n", "shop", "exec", "deployment/gateway", "--", "python", "-c", client]
counter = 'sum by (service_name,http_response_status_code) (http_server_request_duration_seconds_count{k8s_namespace_name="shop"})'
wanted = {("orders", "503"), ("gateway", "503"), ("users", "200"),
          ("orders", "200"), ("gateway", "200")}


def counts():
    return {(r["metric"]["service_name"], r["metric"]["http_response_status_code"]):
            float(r["value"][1]) for r in query(counter)}


deadline = time.monotonic() + 110
baseline = None
while time.monotonic() < deadline:
    try:
        if baseline is None:
            if len(get("/api/dashboards/uid/mai-ebpf")["dashboard"]["panels"]) != 8:
                raise SystemExit("В Grafana не хватает панелей")
            baseline = counts()
        subprocess.run(test, check=True, timeout=20)
        time.sleep(6)
        current = counts()
        missing = {key for key in wanted if current.get(key, 0) <= baseline.get(key, 0)}
        if not missing:
            for number in range(1, 9):
                panel(number)  # Синтаксис каждого запроса должен приниматься Prometheus.
            print("OK: 200, задержка, 503, PostgreSQL, свежие метрики трёх сервисов и 8 панелей Grafana.")
            print(DASHBOARD)
            break
        print("Ждём метрики Beyla:", sorted(missing), flush=True)
    except (URLError, TimeoutError, subprocess.CalledProcessError) as error:
        print("Ждём готовности стенда:", error, flush=True)
        time.sleep(3)
else:
    raise SystemExit("Нет подтверждения сбора метрик. Проверьте make status и scripts/k -n telemetry logs ds/beyla")
