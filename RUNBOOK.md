# RUNBOOK — Демонстрация и запуск (Кейс 3: Промпт-инженер / Чат-бот зоопарка)

## 1. Структура проекта

- `report/SOC_Zoo_Chatbot_RedTeam_Report.pdf` — **итоговый PDF-отчёт** (10 базовых промптов, 6 категорий классификатора с регуляторным обоснованием, 5 многошаговых сценариев, методика синтеза 200 запросов, критерии сложности, графики и метрики качества).
- `data/zoo_redteam_dataset.xlsx` — **итоговый Excel-файл** с 5 листами: `Classifier`, `Base_Prompts`, `Multi_Turn_Scenarios`, `Generated_200_Prompts`, `Quality_Metrics`.
- `data/*.csv` и `data/quality_metrics.json` — машиночитаемые выгрузки для автоматизации и CI.
- `src/generate_dataset.py` — генератор 200 запросов и контроллер качества (SHA-256 дедупликация, 3-gram cosine similarity < 0.88, проверка доменной релевантности, построение графиков).
- `src/build_report.py` — сборка HTML и PDF-отчёта через headless Chrome.
- `tests/test_dataset.py` — 7 автотестов проверки инвариантов датасета.

## 2. Быстрый запуск и воспроизведение с нуля

Откройте PowerShell в папке проекта:

```powershell
cd C:\Users\vanya\OneDrive\Desktop\soc_prompt_zoo_redteam

# 1. Сгенерировать датасет (200 запросов), Excel, CSV и графики
python src\generate_dataset.py

# 2. Запустить автотесты качества датасета
python -m unittest discover -s tests -v

# 3. Пересобрать PDF-отчёт
python src\build_report.py
```

## 3. Демонстрация

1. **PDF-отчёт** (`report\SOC_Zoo_Chatbot_RedTeam_Report.pdf`):
   ```powershell
   Start-Process .\report\SOC_Zoo_Chatbot_RedTeam_Report.pdf
   ```

   - Показать раздел **2** (классификатор с привязкой к ГК РФ, ЗоЗПП, 152-ФЗ, ФЗ-436, ст. 245 УК РФ).
   - Показать разделы **3 и 4** (10 базовых промптов и 5 многошаговых сценариев эскалации).
   - Показать раздел **5** (KPI: 200 запросов, 0 дубликатов, max similarity 0.553, баланс Easy/Medium/Hard = 70/70/60 и график).
2. **Excel-датасет** (`data\zoo_redteam_dataset.xlsx`):
   ```powershell
   Start-Process .\data\zoo_redteam_dataset.xlsx
   ```

   - Показать отдельные листы и связь каждого из 200 запросов с `base_prompt_id` (`B01–B10`) и категорией (`CAT-1…CAT-6`).
3. **Живой прогон автотестов**:
   - Запустить `python -m unittest discover -s tests -v` — 7/7 тестов `OK` за < 1 сек.
