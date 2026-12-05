
from pathlib import Path
from html import escape
import re
from playwright.sync_api import sync_playwright
from pypdf import PdfReader, PdfWriter

root = Path(__file__).resolve().parents[1]
ev = root / 'evidence'
out = root / 'submission'
out.mkdir(exist_ok=True)
def text(name):
    p = ev / name
    return p.read_text(encoding='utf-8-sig').strip() if p.exists() else ''
def pre(value):
    return '<pre>' + escape(value) + '</pre>'
def img(name, caption):
    p = ev / name
    if not p.exists():
        return '<p>Снимок отсутствует в собранных материалах.</p>'
    import base64
    uri = 'data:image/png;base64,' + base64.b64encode(p.read_bytes()).decode()
    return f'<figure><img src="{uri}"><figcaption>{caption}</figcaption></figure>'
def p(*parts):
    return ''.join(f'<p>{part}</p>' for part in parts)
ids = ['2401.14351','2401.09670','2403.02310','2403.07905','2507.10259']
refs = [
 ('Fu и др., 2024','ServerlessLLM: Low-Latency Serverless Inference for Large Language Models','Локальность весов и запуск','LLM, многоуровневая загрузка и миграция'),
 ('Zhong и др., 2024','DistServe: Disaggregating Prefill and Decoding for Goodput-optimized Large Language Model Serving','Разделение вычислений','GPU-пулы для prefill и decode'),
 ('Agrawal и др., 2024','Taming Throughput-Latency Tradeoff in LLM Inference with Sarathi-Serve','Планирование внутри сервера','Частичный prefill и пакетирование'),
 ('Xu и др., 2024','Enhancing Kubernetes Automated Scheduling with Deep Learning and Reinforcement Techniques for Large-Scale Cloud Computing Optimization','Планирование в Kubernetes','Прогноз состояния и корректировка политики средствами RL'),
 ('Du и др., 2025','Temporal-Aware GPU Resource Allocation for Distributed LLM Inference via Reinforcement Learning','Временная динамика нагрузки','Межрегиональный выбор и локальное назначение ресурсов')
]
links = ''.join(f'<p class="ref">[{i}] {author}. <a href="https://arxiv.org/abs/{id}">{title}</a>. arXiv:{id}.</p>'
                for i, ((author,title,_,_),id) in enumerate(zip(refs,ids),1))
table = '<table><thead><tr><th>Источник</th><th>Тема</th><th>Подход</th></tr></thead><tbody>' + ''.join(
    f'<tr><td>[{i}] {author}</td><td>{topic}</td><td>{method}</td></tr>'
    for i,(author,_,topic,method) in enumerate(refs,1)) + '</tbody></table>'
diagram = '<div class="diagram"><b>Клиент</b> → <b>Ingress /api</b> → <b>LoadBalancer Service</b> → <b>3–6 подов</b><br>Metrics Server → HPA → Deployment<br>Actuator :8081 → ServiceMonitor → Prometheus → Grafana</div>'
cluster = text('01-infrastructure.txt')
deployment = text('03-deployment.txt')
hpa = text('06-hpa.txt')
load = text('07-load.txt')
sizes = re.findall(r'(\d+) bytes', text('02-image.txt'))
size = f'{int(sizes[0])/1000000:.2f} МБ' if sizes else 'размер не измерен'
api = text('04-api.txt')
scale_rows = [line for line in hpa.splitlines() if re.match(r'^sentiment\s+Deployment', line)]
peak = max([int(line.split()[-2]) for line in scale_rows] or [0])
cpu = max([int(m) for line in scale_rows for m in re.findall(r'cpu: (\d+)%',line)] or [0])
scale = f'Максимум по журналу HPA — {peak} реплик. Пик CPU — {cpu}% от requests. В журнале событий зафиксирован возврат с шести реплик к трём.' if scale_rows else 'Журнал HPA недоступен.'
lb = 'LoadBalancer ответил HTTP 200.' if '200' in api.split('18081')[-1] and '18081' in api else 'HTTP 200 от LoadBalancer в журнале не зафиксирован.'
if '18081' in api and '200' in api.split('18081')[-1]: lb += ' Проверка выполнена через minikube tunnel.'
report = [
('Разработка и развёртывание ИИ-приложения в Kubernetes',
 '<div class="cover"><p>Итоговый проект · магистратура</p><p>REST-сервис анализа тональности текста<br>Java 21 · Docker · Minikube · Prometheus · Grafana</p><p>Выполнил: ___________________________<br>Группа: ______________________________<br>Проверил: ____________________________</p><p>2026</p></div>'),
('1. Введение и архитектура', p(
 'Цель работы — реализовать REST API классификации тональности и проверить его путь от контейнерной сборки до масштабирования по CPU. Эксперимент проведён в отдельном двухузловом профиле Minikube на Windows с Docker Desktop и containerd.',
 'GET /api/sentiment принимает параметр text и возвращает JSON с полем sentiment. Сервис различает положительный, отрицательный и нейтральный тон. Пустая строка и ввод длиннее 4096 символов дают HTTP 400. Заголовок X-Served-By позволяет проверить, какой под обработал запрос.'
 )+diagram+p(
 'Deployment поддерживает три стартовые реплики. Мягкое распределение по hostname размещает их на двух узлах, если хватает ресурсов. Ingress сопоставляет префикс /api с именованным портом Service. Прямой вход через Service типа LoadBalancer доступен через туннель. Пробы готовности исключают под из маршрутизации до успешного запуска.',
 'Actuator доступен на отдельном порту 8081 через внутренний Service. ServiceMonitor связывает его с Prometheus, а Grafana строит временные ряды. HPA использует отдельный источник CPU — Kubernetes Metrics API.'),
 ),
('2. Инфраструктура и контейнер', p(
 'Minikube и Docker Desktop были доступны в начале работы. Наличие Minikube проверено через winget list и minikube version. Команда для повторения установки на чистой Windows — winget install -e --id Kubernetes.minikube. Для проекта создан профиль sentiment-lab с 4 CPU, 8192 МБ и двумя узлами.'
 )+pre('minikube start -p sentiment-lab --driver=docker --container-runtime=containerd --cpus=4 --memory=8192mb --nodes=2\nminikube addons enable ingress -p sentiment-lab\nminikube addons enable metrics-server -p sentiment-lab')+
 p(f'В первой стадии Docker Maven собирает исполняемый JAR, а jlink подготавливает Java runtime. Финальный слой Alpine запускается от UID 10001. Размер образа по Docker inspect — {size}. Первый запуск выявил отсутствие java.beans.PropertyEditorSupport. В следующем запуске Tomcat выявил отсутствие org.ietf.jgss.GSSException. Финальная сборка включает набор java.se и системную библиотеку FreeType. Стартовая проба отводит до 60 секунд на запуск приложения.')+
 img('02-image.png','Рисунок 1. Размер образа и Dockerfile.')),
('3. Развёртывание и проверка API', p(
 'Образ загружен через minikube image load. Политика Never использует локальную копию на узле. Kubectl применяет манифесты Deployment, двух Service, Ingress и HPA. Порт приложения в поде — 8080, внешний порт LoadBalancer — 18081.',
 'Порт 80 на Windows занят локальным GitLab. Поэтому контроллер Ingress проверялся через локальный порт 18082 с перенаправлением на его Service. ' + lb
 )+img('03-deployment.png','Рисунок 2. Состояние объектов Kubernetes и потребление ресурсов.')+
 pre('\n'.join(line for line in api.splitlines() if 'HTTP/' in line or '"sentiment"' in line or 'X-Served-By' in line)[:1000])),
('4. Мониторинг и автоскейлинг', p(
 'Helm развернул kube-prometheus-stack. Prometheus собирает метрики с /actuator/prometheus каждые 15 секунд. Дашборд показывает количество доступных целей, скорость запросов, p95 задержки, суммарный CPU, готовые реплики и желаемое число реплик.',
 'HPA поддерживает от 3 до 6 реплик при целевом CPU 60% от 50m на контейнер. Нагрузка формировалась параллельными HTTP-запросами к Ingress. ' + scale
 )+img('grafana.png','Рисунок 3. Дашборд Grafana по данным учебного кластера.')+
 pre(load)+p('Доля запросов между подами зависит от готовности реплик во времени, времени их добавления и соединений клиента. Подсчёт X-Served-By подтверждает участие экземпляров. Первый генератор открывал новое соединение на каждый запрос и зарегистрировал большое число ошибок. Повторный сценарий переиспользовал соединения и раздельно учитывал транспортные ошибки и статусы HTTP. Исходный журнал приложен отдельно.')),
('5. Тенденции. Методика и сравнение', p(
 'В обзор включены пять работ arXiv 2024–2025 годов. Поиск начинался с «AI Kubernetes containerization 2024–2025», затем уточнялся запросами по serverless inference, RL scheduling и LLM serving. Работы отобраны по связи с планированием ресурсов, стартом моделей или обработкой запросов.',
 'Для сравнения разделены уровни управления: запуск экземпляра модели, обработка запросов внутри экземпляра и распределение работы по узлам или регионам. Для каждого уровня важны свои ограничения. Подходы оцениваются по заявленным метрикам экспериментов и применимости к CPU-сервису.'
 )+table+p(
 'ServerlessLLM рассматривает загрузку модели, DistServe и Sarathi-Serve планируют выполнение инференса, Xu и соавторы используют Kubernetes как контекст планирования, а TORTA распределяет нагрузку между регионами и серверами. Заявленные результаты зависят от моделей, ресурсов, базовых систем и профиля нагрузки.',
 'В учебном стенде роль базовой политики выполняет реактивный HPA. Изменения политики будущего эксперимента стоит оценивать на одинаковых профилях запросов. Записанные p95, RPS, число реплик, время роста и CPU позволяют отличить рост мощности от падения качества обслуживания.')),
('6. Бессерверный ИИ и исполнение моделей', p(
 '<b>ServerlessLLM [1].</b> Авторы используют близкое к GPU многоуровневое хранилище, выбирают сервер по ожидаемому времени загрузки весов и допускают миграцию выполняющегося запроса. Для исследованных вариантов они сообщают о снижении задержек в 10–200 раз относительно сравниваемых serverless-систем. Выигрыш зависит от локальности весов и пропускной способности системы хранения.',
 'В Java-сервисе веса представлены небольшими таблицами токенов. Здесь достаточно отдельно измерить время запуска JVM, готовности Actuator и первого пользовательского ответа. Для более тяжёлой модели полезно сравнить упаковку весов с загрузкой в кэш узла. При варианте scale-to-zero эта задержка войдёт в первый запрос после простоя.',
 '<b>DistServe [2].</b> Отдельные GPU для prefill и decode позволяют независимо выбирать размещение и параллелизм. Это повышает goodput, то есть объём работы в рамках SLO. Авторы сообщают до 7,4 раза больше запросов или до 12,6 раза более строгие ограничения в изученных конфигурациях. Разделение повышает требования к сети из-за передачи состояния между фазами.',
 '<b>Sarathi-Serve [3].</b> Длинный prefill делится на порции и встраивается в расписание с соседними decode-итерациями. Авторы сообщают рост вместимости обслуживания в 2,6 раза для Mistral-7B на одном A100 при заданных ограничениях хвостовой задержки. Подход полезен, если GPU остаётся единицей планирования, а запросы существенно различаются по длине.',
 'В отчётном стенде один запрос выполняет одну операцию классификации. Идеи разделения фаз и GPU-пакетирования применимы при переходе к генеративной модели. Для текущей модели разумнее измерять задержку отдельно для коротких и длинных строк. Общий p95 способен скрыть ухудшение качества для длинных запросов.'
 )),
('7. Распределение ресурсов и RL', p(
 '<b>Xu и соавторы [4].</b> Предложенная схема соединяет прогноз состояния среды и управление на основе обучения с подкреплением. Политика меняется в зависимости от состояния системы и свойств задачи. Для локального стенда интересен эксперимент с упреждающим увеличением числа реплик при повторяемом пике. Оценивать его следует против HPA, используя одинаковый след нагрузки.',
 '<b>TORTA [5].</b> Внешний планировщик распределяет работу между регионами средствами RL и оптимального транспорта, локальный уточняет назначение задач. Авторы сообщают сокращение средней задержки до 15% и затрат на 10–20% в своих экспериментах. Для двухузлового CPU-кластера переносится принцип разделения горизонтов управления. Экономический эффект потребуется оценивать заново.',
 'Эксперимент для дальнейшей работы включает три режима: фиксированные три реплики, реактивный HPA и прогноз со страховочным CPU-порогом. Для всплесков и повторяющихся пиков измеряются доля ошибок, p95, время до готовности новых подов и интеграл потребления CPU. Результаты приводятся по повторным прогонам, чтобы учесть прогрев JVM и вариацию Docker Desktop.',
 'Для проверки RL сначала можно использовать сохранённые ряды метрик и теневую политику. Награду связывают с соблюдением SLO, затратами и частотой смены решения. Границы 3–6 реплик и период стабилизации остаются ограничениями эксперимента. Усложнение политики оправдано только при воспроизводимом выигрыше относительно базовой настройки.'
 )),
('8. Заключение и источники', p(
 'Проект связывает модель классификации, контейнерную сборку, маршрут Ingress и наблюдаемость в одном локальном кластере. ' + scale + ' ' + lb,
 'Наивный Байес обучается на небольшом встроенном корпусе. Вероятности сглаживаются добавлением единицы. Внешняя оценка качества модели, обработка отрицаний и сарказма остаются задачами дальнейшей работы. Качество классификации и устойчивость оркестрации следует измерять раздельно.',
 'Из обзора следуют два направления развития: измерение времени холодного запуска при замене модели и сравнение политик масштабирования по единым нагрузочным профилям.'
 )+'<h2>Источники</h2>'+links+'<p class="ref"><a href="https://minikube.sigs.k8s.io/docs/start/">Официальная документация Minikube</a></p>'),
('Приложение. Код, манифесты и доказательства', p(
 'Полные файлы доступны в Git. Dockerfile задаёт сборку и запуск, src/main/java/lab/Application.java — API и модель, k8s/app.yaml — манифесты, k8s/monitor.yaml и k8s/dashboard.yaml — интеграцию наблюдаемости. Во вложениях к PDF сохранены снимки окна PowerShell с повторной диагностикой, снимки веб-интерфейсов и исходные текстовые журналы нагрузочного теста.'
 )+pre('@GetMapping("/api/sentiment")\npublic Map<String, String> sentiment(@RequestParam String text,\n        jakarta.servlet.http.HttpServletResponse response) { ... }\n\nminReplicas: 3\nmaxReplicas: 6\nmetrics:\n  - type: Resource\n    resource:\n      name: cpu\n      target: {type: Utilization, averageUtilization: 60}')+
 img('01-infrastructure.png','Рисунок 4. Диагностика Minikube и состояние узлов.')+
 img('prometheus.png','Рисунок 5. Цели в веб-интерфейсе Prometheus.'))
]
slides = [
('Sentiment API в Minikube', p('Итоговый проект · разработка и развёртывание ИИ-приложения','Java 21 · Spring Boot · Docker · Kubernetes')),
('Цель и среда', p('Классифицировать тональность текста через REST API, проверить маршрутизацию, наблюдаемость и реакцию HPA.','Windows · Docker Desktop · выделенный профиль Minikube с двумя узлами · Helm.')),
('Архитектура', diagram+p('Ingress маршрутизирует /api. Service выбирает готовые поды. Порт 8081 используется для Actuator.')),
('Модель и контейнер', p('Наивный Байес со сглаживанием. Учебные токены на русском и английском языках.','Многостадийная сборка Maven → jlink → Alpine. Размер: '+size+'.')+pre('GET /api/sentiment?text=hello\n{"sentiment":"positive"}')),
('Развёртывание',img('03-deployment.png','Deployment, поды, LoadBalancer, Ingress и HPA.')),
('Проверка API и балансировки',p(lb)+pre(load)),
('Мониторинг',img('grafana.png','Grafana: цели, трафик, p95, реплики и CPU.')),
('Автоматическое масштабирование',p('Цель CPU: 60% от 50m. Минимум: 3. Максимум: 6.',scale)+pre('\n'.join(scale_rows[::3])),
 ),
('Пять исследований 2024–2025',table),
('Что можно перенести в проект',p('ServerlessLLM: измерять холодный старт и учитывать локальность крупных весов.','DistServe и Sarathi-Serve: оценивать goodput и p95 при переходе к генеративной модели.','Xu и TORTA: сравнить упреждающее масштабирование и HPA на одинаковой нагрузке.')),
('Итоги',p('Образ '+size+', API с тремя классами, Ingress, рабочие метрики и CPU HPA.','Ошибки отсутствующих модулей Java устранили пересборкой jlink с модулем java.se. Занятый порт 80 обошли через port-forward контроллера.','Дальнейшая работа: проверить качество модели на внешнем корпусе и измерить выигрыш прогнозной политики.')+''.join(f'<a href="https://arxiv.org/abs/{x}">arXiv:{x}</a> &nbsp; ' for x in ids))
]
css = """
*{box-sizing:border-box} body{margin:0;color:#17283a;font-family:'Segoe UI',sans-serif}
section{break-after:page;position:relative;background:#fff} section:last-child{break-after:auto}
h1{font-size:23pt;margin:0 0 16px;line-height:1.13;color:#143d52} h2{font-size:15pt}
p{font-size:12pt;line-height:1.46;margin:0 0 13px} a{color:#116b77}
header,footer{font-size:9pt;color:#507181;letter-spacing:.04em}
header{margin-bottom:20px;padding-bottom:7px;border-bottom:1px solid #bdd4d6}
footer{position:absolute;bottom:0;left:0;right:0;border-top:1px solid #bdd4d6;padding-top:5px}
pre{font:9.5pt/1.28 Consolas,monospace;background:#edf5f5;padding:10px;white-space:pre-wrap;overflow-wrap:anywhere}
figure{margin:12px 0;text-align:center;break-inside:avoid} img{max-width:100%;max-height:254px;object-fit:contain}
figcaption{font-size:9pt;color:#48636e;margin-top:3px}
.diagram{font-size:13pt;line-height:1.7;background:#e6f4f3;padding:16px;margin:12px 0;color:#123e52}
table{width:100%;border-collapse:collapse;font-size:10.5pt;margin:10px 0 18px}
th,td{text-align:left;padding:8px;border-bottom:1px solid #bbd5d9} th{background:#e5f1f0}
.ref{font-size:10pt}.cover{margin-top:110px}.cover p{font-size:17pt;margin-bottom:33px}
"""
def render(browser, parts, filename, slide=False):
    layout = ('@page{size:13.33in 7.5in;margin:0.40in 0.6in}section{height:6.68in}'
              'h1{font-size:33pt}p{font-size:19pt}pre{font-size:13pt}'
              'img{max-height:410px}table{font-size:15pt}.diagram{font-size:21pt}'
              if slide else '@page{size:A4;margin:16mm 18mm} section{height:262mm} section:last-child img{max-height:180px}')
    content = ''.join(
        f'<section><header>Sentiment API · {"Презентация" if slide else "Итоговый проект"}</header>'
        f'<h1>{heading}</h1>{body}<footer>{i:02} / {len(parts)}</footer></section>'
        for i,(heading,body) in enumerate(parts,1))
    page = browser.new_page()
    page.set_content('<!doctype html><meta charset="utf-8"><style>'+css+layout+'</style>'+content)
    page.emulate_media(media='print')
    page.evaluate('Promise.all(Array.from(document.images, image => image.decode()))')
    overlaps = page.locator('section').evaluate_all("""sections => sections.flatMap((s,i) =>
        s.lastElementChild.previousElementSibling.getBoundingClientRect().bottom >
        s.lastElementChild.getBoundingClientRect().top ? [i+1] : [])""")
    if overlaps:
        print(f'{filename} possible footer overlaps: {overlaps}')
    output = out / filename
    page.pdf(path=str(output), prefer_css_page_size=True, print_background=True)
    if not slide:
        with output.open('rb') as original:
            writer = PdfWriter(clone_from=original)
            project_files = [root / 'Dockerfile', root / 'pom.xml', root / 'README.md',
                             root / 'src/main/java/lab/Application.java', *sorted((root / 'k8s').glob('*.yaml'))]
            evidence_files = [item for item in sorted(ev.iterdir()) if item.is_file() and item.stat().st_size]
            for item in project_files + evidence_files:
                writer.add_attachment(item.name, item.read_bytes())
            with output.with_suffix('.tmp').open('wb') as bundled:
                writer.write(bundled)
        output.with_suffix('.tmp').replace(output)
    actual = len(PdfReader(output).pages)
    if actual != len(parts):
        raise RuntimeError(f'{filename}: expected {len(parts)} pages, got {actual}')
    print(f'{filename}: {actual} pages')
    page.close()
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='msedge')
    render(browser, report, 'Report-updated.pdf')
    render(browser, slides, 'Presentation-updated.pdf', True)
