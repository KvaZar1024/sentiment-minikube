# Sentiment API в Minikube

Учебное приложение на Java 21 и Spring Boot. Мультиномиальный наивный Байес обучается при запуске на компактном встроенном словаре английских и русских примеров. Модель выдаёт positive, negative или neutral. Для текста без знакомых слов ответ neutral. Малый корпус ограничивает покрытие, отрицания и сарказм не моделируются, точность на внешнем корпусе не измерялась.

## Развёртывание из PowerShell

```powershell
winget install -e --id Kubernetes.minikube
winget install -e --id Helm.Helm
minikube start -p sentiment-lab --driver=docker --container-runtime=containerd --cpus=4 --memory=8192mb --nodes=2
minikube addons enable ingress -p sentiment-lab
minikube addons enable metrics-server -p sentiment-lab

docker build -t sentiment:1.0.2 .
docker image inspect sentiment:1.0.2 --format '{{.Size}}'
minikube image load sentiment:1.0.2 -p sentiment-lab

kubectl --context sentiment-lab apply -f k8s/app.yaml
kubectl --context sentiment-lab -n sentiment rollout status deployment/sentiment
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update prometheus-community
helm --kube-context sentiment-lab upgrade --install prometheus prometheus-community/kube-prometheus-stack --version 94.5.0 -n monitoring --create-namespace -f k8s/helm-values.yaml
kubectl --context sentiment-lab apply -f k8s/monitor.yaml -f k8s/dashboard.yaml
kubectl --context sentiment-lab -n sentiment get pods,svc,ingress,hpa -o wide
```

Docker Desktop должен работать в режиме Linux containers. На Windows при занятом порте 80 используйте отдельное окно с `kubectl --context sentiment-lab -n ingress-nginx port-forward svc/ingress-nginx-controller 18082:80`. Запросы к 18082 проходят через контроллер Ingress. Для доступа напрямую через LoadBalancer запустите в отдельном окне `minikube tunnel -p sentiment-lab` и проверьте EXTERNAL-IP сервиса. В этой конфигурации прямой запрос: `curl.exe -i http://127.0.0.1:18081/api/sentiment?text=hello`.

```powershell
curl.exe -i 'http://127.0.0.1:18082/api/sentiment?text=hello'
curl.exe -G --data-urlencode 'text=terrible' 'http://127.0.0.1:18082/api/sentiment'
python scripts/load.py 120
```

Заголовок X-Served-By показывает имя пода. Для наблюдения HPA запустите `kubectl --context sentiment-lab -n sentiment get hpa -w` в отдельном окне. Целевой CPU составляет 60% от запроса 50m на контейнер, диапазон составляет 3–6 реплик. Metrics Server поставляет CPU в HPA независимо от Prometheus.

## Доказательства и документы

В submission находятся [отчёт PDF](submission/Report-updated.pdf) и [презентация PDF](submission/Presentation-updated.pdf). Сценарий scripts/evidence.ps1 сохраняет выводы команд и нагрузочного теста. Для скриншотов и PDF нужны Microsoft Edge и пакеты Python: `python -m pip install playwright pypdf`. Для снимков окна PowerShell запустите `powershell -ExecutionPolicy Bypass -File scripts/capture-console.ps1`. Журналы нагрузочного теста сохранены в текстовом виде. Для веб-скриншотов и PDF порядок запуска: `python scripts/screenshots.py`, затем `python scripts/documents.py`. Сценарии используют локальные порты из разделов развёртывания и мониторинга.

## Мониторинг

```powershell
kubectl --context sentiment-lab -n monitoring port-forward svc/prometheus-kube-prometheus-prometheus 19092:9090
kubectl --context sentiment-lab -n monitoring port-forward svc/prometheus-grafana 13002:80
```

Команды запускаются в отдельных окнах. Prometheus доступен на http://127.0.0.1:19092/targets. В Grafana откройте http://127.0.0.1:13002/d/sentiment/sentiment-api. Имя пользователя admin, пароль хранится в ключе admin-password секрета prometheus-grafana. Prometheus опрашивает /actuator/prometheus на 8081 через ServiceMonitor. Дашборд показывает количество доступных целей, RPS, p95, готовые реплики, CPU в ядрах и желаемые реплики HPA.

Код модели находится в src/main/java/lab/Application.java. Манифесты находятся в k8s. Выводы команд и снимки подготовки проекта находятся в evidence.
