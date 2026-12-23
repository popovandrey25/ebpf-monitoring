SHELL := /bin/bash
.DEFAULT_GOAL := help
.PHONY: help setup up deploy status check load scale failure reset results logs down demo

help:
	@echo 'make up        Подготовить окружение, развернуть и проверить стенд'
	@echo 'make demo      Пройти все этапы автоматически (около 4 минут)'
	@echo 'make load      Запустить k6 в фоне на 4 минуты'
	@echo 'make scale     Увеличить orders до трёх реплик'
	@echo 'make failure   Удалить один под orders и дождаться замены'
	@echo 'make reset     Остановить нагрузку и вернуть одну реплику'
	@echo 'make status    Состояние подов и ссылка на Grafana'
	@echo 'make logs      Статистика последнего прогона k6'
	@echo 'make results   Итоги последнего завершённого прогона'
	@echo 'make check     Проверить приложение и сбор метрик'
	@echo 'make down      Удалить только учебный кластер с его данными'

setup:
	@scripts/setup

up: setup
	@scripts/cluster up
	@$(MAKE) --no-print-directory deploy

deploy:
	@scripts/deploy
	@scripts/telemetry
	@scripts/ready
	@$(MAKE) --no-print-directory check

status:
	@scripts/k -n shop get pods
	@scripts/k -n telemetry get pods
	@echo 'http://127.0.0.1:13000/d/mai-ebpf/magazin-http-metriki-ebpf'

check:
	@python3 tests/check.py

load:
	@scripts/k -n telemetry delete job load --ignore-not-found --timeout=60s
	@scripts/k -n telemetry apply -f k8s/load.yaml
	@echo 'k6: 1 мин норма → 1 мин задержка → 1 мин ошибки → 1 мин восстановление'
	@echo 'http://127.0.0.1:13000/d/mai-ebpf/magazin-http-metriki-ebpf'

scale:
	@scripts/k -n shop scale deploy/orders --replicas=3
	@scripts/k -n shop rollout status deploy/orders --timeout=90s
	@scripts/k -n shop get pods -l app=orders

failure:
	@scripts/failure

reset:
	@scripts/k -n telemetry delete job load --ignore-not-found --timeout=60s
	@scripts/k -n shop scale deploy/orders --replicas=1
	@scripts/k -n shop rollout status deploy/orders --timeout=90s

logs:
	@scripts/k -n telemetry logs job/load

demo:
	@$(MAKE) --no-print-directory reset
	@$(MAKE) --no-print-directory load
	@sleep 40
	@$(MAKE) --no-print-directory scale
	@sleep 145
	@$(MAKE) --no-print-directory failure
	@scripts/k -n telemetry wait --for=condition=complete job/load --timeout=120s
	@$(MAKE) --no-print-directory results

results:
	@python3 scripts/results.py

down:
	@scripts/cluster down
