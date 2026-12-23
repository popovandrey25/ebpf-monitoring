"""Показатели в конце каждой фазы. Время привязано к старту контейнера k6."""
import datetime as dt
import json
import math
import subprocess

from metrics import DASHBOARD, panel

pods = json.loads(subprocess.check_output([
    "scripts/k", "-n", "telemetry", "get", "pods", "-l", "job-name=load", "-o", "json",
]))["items"]
if not pods or pods[0]["status"]["phase"] != "Succeeded":
    raise SystemExit("Нужен завершённый прогон make load. Проверьте make status и make logs.")
stamp = pods[0]["status"]["containerStatuses"][0]["state"]["terminated"]["startedAt"]
start = int(dt.datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp())


def sample(number, second):
    points = panel(number, start + second)
    if len(points) != 1 or not math.isfinite(value := float(points[0]["value"][1])):
        raise SystemExit("Нет метрик для этого интервала. Повторите make demo.")
    return value


print("Gateway за 30 с перед каждой отметкой. Поды orders учитываются при наличии трафика.")
print("Этап             Время    Запросов/с   p95, мс     5xx     Подов")
for i, title in enumerate(("Штатно", "Задержка", "Ошибки", "Восстановление")):
    t = 50 + 60 * i
    rps, latency, errors, count = [sample(n, t) for n in range(1, 5)]
    print(f"{title:16} {t:3} с {rps:12.1f} {latency:9.1f} {errors:7.1f}% {count:7.0f}")
print(f"{DASHBOARD}?from={start * 1000}&to={(start+240) * 1000}")
