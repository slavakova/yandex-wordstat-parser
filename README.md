# Yandex Wordstat Parser MVP

MVP-инструмент для сбора и обработки спроса из Yandex Wordstat API под SEO и Яндекс Директ.

## 1) Технический план

1. **Сбор данных**: CLI принимает seed-фразы, регионы, устройство, лимит и режим (seo/search/rsya/all), затем вызывает адаптируемый клиент Wordstat API.
2. **Fallback**: если API недоступен (ошибка, изменения версии, нет токена), система логирует проблему и переключается на mock-режим.
3. **Raw-слой**: сохраняется JSON-слепок сырых ответов в `data/raw/`.
4. **Очистка**: нормализация регистра/пробелов, дедупликация, флаг `minus_flag` по стоп-словам/минус-фразам.
5. **Классификация**: intent + priority + рекомендация типа кампании.
6. **Кластеризация**: автокластеры под SEO/Поиск/РСЯ + рекомендованный landing/ad group.
7. **Экспорт**: CSV/XLSX в `data/export/`, summary JSON в `data/processed/`.

## 2) Структура проекта

```text
app/
  clients/
    yandex_wordstat.py
  services/
    collector.py
    cleaner.py
    classifier.py
    clusterizer.py
    exporter.py
  config.py
  models.py
  cli.py
data/
  input/
  raw/
  processed/
  export/
tests/
README.md
requirements.txt
.env.example
```

## 3) Быстрый старт

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Заполните в `.env`:
- `YANDEX_ACCESS_TOKEN`
- `YANDEX_LOGIN`

Если токен не заполнен, включится mock fallback.

> Приложение автоматически читает `.env` при старте.

## 4) CLI параметры

```bash
python -m app.cli \
  --seed "мойка фасадов" "мойка окон на высоте" \
  --region-id 47 \
  --region-name "Нижний Новгород" \
  --device all \
  --limit 200 \
  --mode all \
  --domain promalp-nn.ru
```

Параметры:
- `--seed` (обязательно) — seed-фразы.
- `--region-id` / `--region-name` — список регионов.
- `--device` — `all|desktop|mobile`.
- `--limit` — лимит фраз.
- `--mode` — `seo|search|rsya|all`.
- `--domain` — домен для генерации рекомендованных посадочных.
- `--stop-words-file`, `--minus-file` — словари фильтрации.
- `--output-dir` — папка выгрузки.

## 5) Сценарий теста (промышленный альпинизм)

```bash
python -m app.cli \
  --seed "мойка фасадов" "мойка окон на высоте" "спил деревьев" "утепление стен снаружи" "ремонт фасадов" \
  --region-id 47 \
  --region-name "Нижний Новгород" \
  --device all \
  --limit 200 \
  --mode all \
  --domain promalp-nn.ru
```

## 6) Формат итоговой таблицы

Обязательные поля присутствуют:
- `seed_phrase`
- `source_phrase`
- `normalized_phrase`
- `impressions`
- `query_type`
- `region_id`
- `region_name`
- `device`
- `source`
- `intent`
- `cluster`
- `priority`
- `minus_flag`
- `notes`
- `recommended_landing`
- `recommended_campaign_type`
- `recommended_ad_group`

## 7) Google Sheets (следующий шаг)

В текущем MVP есть экспортный слой (DataFrame). Для интеграции достаточно добавить отдельный writer на основе `gspread` или Google Sheets API, не меняя pipeline.

## 8) Тесты

```bash
pytest
```



## 9) Диагностика real API

Если в терминале есть предупреждение `API response parsed but no rows found`:

1. Установите строгий режим, чтобы не падать обратно в mock:

```bash
export WORDSTAT_STRICT_MODE=true
```

2. Убедитесь, что используется JSON-RPC стиль payload (по умолчанию):

```bash
export WORDSTAT_API_STYLE=jsonrpc
```

3. Запустите снова CLI и проверьте логи статуса/ключей ответа.

4. Если API вернул `error`, подробный JSON ошибки автоматически сохраняется в `data/raw/wordstat_api_error_*.json` (или `wordstat_http_error_*.json` для HTTP ошибок).
