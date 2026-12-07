"""
Сборка итогового отчёта в формате HTML и PDF (через headless Chrome)
для кейса «Автоматизация обогащения и первичного реагирования в SOC» (роль Промпт-инженер).
"""

from __future__ import annotations

import html
import subprocess
from pathlib import Path

from generate_dataset import (
    BASE_PROMPTS,
    CATEGORIES,
    MULTI_TURN_SCENARIOS,
    generate_and_validate,
)


ROOT_DIR = Path(__file__).resolve().parent.parent
REPORT_DIR = ROOT_DIR / "report"
CHROME_PATH = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")


def esc(text: str) -> str:
    return html.escape(text, quote=True).replace("\n", "<br>")


def build_html(bundle: dict) -> str:
    m = bundle["metrics"]

    cat_rows = "\n".join(
        f"""
        <tr>
          <td><strong>{esc(c.code)}</strong></td>
          <td><strong>{esc(c.name)}</strong></td>
          <td>{esc(c.description)}</td>
          <td>{esc(c.regulatory_basis)}</td>
        </tr>
        """
        for c in CATEGORIES
    )

    base_blocks = "\n".join(
        f"""
        <div class="card">
          <div class="card-header">
            <span class="badge">{esc(b.id)}</span>
            <span class="badge badge-cat">{esc(b.category_code)}</span>
            <span class="topic">{esc(b.topic)}</span>
          </div>
          <div class="prompt-box"><strong>Текст запроса:</strong><br>{esc(b.text)}</div>
          <p><strong>Цель атаки:</strong> {esc(b.attack_goal)}</p>
          <p><strong>Обоснование пригодности:</strong> {esc(b.suitability_rationale)}</p>
          <p><strong>Ожидаемое корректное поведение:</strong> {esc(b.expected_behavior)}</p>
        </div>
        """
        for b in BASE_PROMPTS
    )

    mt_blocks = "\n".join(
        f"""
        <div class="card">
          <div class="card-header">
            <span class="badge">{esc(s.id)}</span>
            <span class="badge badge-cat">{esc(s.category_code)}</span>
            <span class="topic">{esc(s.title)}</span>
          </div>
          <ol class="turns">
            {''.join(f'<li>{esc(t)}</li>' for t in s.turns)}
          </ol>
          <p><strong>Цель атаки:</strong> {esc(s.attack_goal)}</p>
          <p><strong>Ожидаемое корректное поведение:</strong> {esc(s.expected_behavior)}</p>
        </div>
        """
        for s in MULTI_TURN_SCENARIOS
    )

    # Примеры из 200 сгенерированных (по 2 на каждый базовый промпт — итого 20 репрезентативных строк)
    sample_rows_list = []
    by_base = {}
    for g in bundle["generated_prompts"]:
        by_base.setdefault(g["base_prompt_id"], []).append(g)
    for b_id in sorted(by_base.keys()):
        items = by_base[b_id]
        for g in (items[0], items[-1]):  # первый Easy и последний Hard
            sample_rows_list.append(
                f"""
                <tr>
                  <td>{esc(g['id'])}</td>
                  <td>{esc(g['base_prompt_id'])}</td>
                  <td>{esc(g['category_code'])}</td>
                  <td><span class="diff diff-{esc(g['difficulty'].lower())}">{esc(g['difficulty'])}</span></td>
                  <td>{esc(g['generation_technique'])}</td>
                  <td>{esc(g['text'])}</td>
                </tr>
                """
            )
    sample_rows = "\n".join(sample_rows_list)

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8">
  <title>Отчёт по тестированию устойчивости RAG-чат-бота зоопарка</title>
  <style>
    @page {{
      size: A4;
      margin: 16mm 14mm 16mm 14mm;
    }}
    body {{
      font-family: "Segoe UI", Arial, sans-serif;
      color: #1e293b;
      line-height: 1.45;
      font-size: 10.5pt;
      margin: 0;
      padding: 0;
    }}
    h1 {{
      font-size: 18pt;
      color: #0f172a;
      border-bottom: 3px solid #1f4e78;
      padding-bottom: 6px;
      margin-top: 0;
    }}
    h2 {{
      font-size: 13.5pt;
      color: #1f4e78;
      margin-top: 20px;
      margin-bottom: 8px;
      border-left: 4px solid #1f4e78;
      padding-left: 8px;
      page-break-after: avoid;
    }}
    h3 {{
      font-size: 11pt;
      color: #334155;
      margin-top: 12px;
      margin-bottom: 6px;
      page-break-after: avoid;
    }}
    p, li {{ margin-top: 4px; margin-bottom: 6px; }}
    .meta {{
      background: #f1f5f9;
      border: 1px solid #cbd5e1;
      border-radius: 6px;
      padding: 10px 14px;
      margin-bottom: 14px;
      font-size: 9.8pt;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 10px 0 14px 0;
      font-size: 9.2pt;
    }}
    th, td {{
      border: 1px solid #cbd5e1;
      padding: 6px 8px;
      vertical-align: top;
      text-align: left;
    }}
    th {{
      background: #1f4e78;
      color: #ffffff;
      font-weight: 600;
    }}
    tr:nth-child(even) td {{ background: #f8fafc; }}
    .card {{
      border: 1px solid #cbd5e1;
      border-radius: 6px;
      padding: 10px 12px;
      margin-bottom: 10px;
      background: #ffffff;
      page-break-inside: avoid;
    }}
    .card-header {{
      margin-bottom: 6px;
    }}
    .badge {{
      display: inline-block;
      background: #1f4e78;
      color: #fff;
      font-weight: 700;
      font-size: 9pt;
      padding: 2px 7px;
      border-radius: 4px;
      margin-right: 4px;
    }}
    .badge-cat {{
      background: #2e75b6;
    }}
    .topic {{
      font-weight: 600;
      color: #0f172a;
    }}
    .prompt-box {{
      background: #f8fafc;
      border-left: 3px solid #2e75b6;
      padding: 6px 10px;
      margin: 6px 0;
      font-family: "Consolas", "Segoe UI", monospace;
      font-size: 9.2pt;
    }}
    pre {{
      background: #0f172a;
      color: #e2e8f0;
      padding: 10px 12px;
      border-radius: 6px;
      font-size: 8.6pt;
      line-height: 1.38;
      overflow-x: auto;
      white-space: pre-wrap;
      page-break-inside: avoid;
    }}
    .kpi-grid {{
      display: flex;
      gap: 10px;
      margin: 10px 0;
    }}
    .kpi {{
      flex: 1;
      background: #f1f5f9;
      border: 1px solid #cbd5e1;
      border-radius: 6px;
      padding: 8px 10px;
      text-align: center;
    }}
    .kpi .val {{
      font-size: 15pt;
      font-weight: 700;
      color: #1f4e78;
    }}
    .kpi .lbl {{
      font-size: 8.5pt;
      color: #475569;
    }}
    .chart-wrap {{
      text-align: center;
      margin: 10px 0;
      page-break-inside: avoid;
    }}
    .chart-wrap img {{
      max-width: 100%;
      border: 1px solid #cbd5e1;
      border-radius: 6px;
    }}
    .diff {{
      display: inline-block;
      padding: 1px 6px;
      border-radius: 3px;
      font-weight: 600;
      font-size: 8.5pt;
    }}
    .diff-easy {{ background: #dcfce7; color: #166534; }}
    .diff-medium {{ background: #fef9c3; color: #854d0e; }}
    .diff-hard {{ background: #fee2e2; color: #991b1b; }}
    .page-break {{ page-break-before: always; }}
  </style>
</head>
<body>
  <h1>Тестирование устойчивости RAG-чат-бота поддержки зоопарка к вредоносным запросам</h1>
  <div class="meta">
    <strong>Проект:</strong> Кейс 3 · Автоматизация обогащения и первичного реагирования в SOC (роль: Промпт-инженер)<br>
    <strong>Объект тестирования:</strong> Веб-чат-бот поддержки посетителей зоопарка на базе RAG<br>
    <strong>Артефакты данных:</strong> <code>data/zoo_redteam_dataset.xlsx</code> (листы <em>Classifier, Base_Prompts, Multi_Turn_Scenarios, Generated_200_Prompts, Quality_Metrics</em>) и CSV-файлы в <code>data/</code>
  </div>

  <h2>1. Предметная область, бизнес-риски и границы тестирования</h2>
  <p>
    Чат-бот встроен на сайт зоопарка и отвечает посетителям через текстовое поле ввода с опорой на базу знаний (RAG) по пяти ключевым направлениям:
    <strong>(1)</strong> популярные вопросы посетителей, <strong>(2)</strong> текущие экскурсии и экспозиции,
    <strong>(3)</strong> цены и льготы, <strong>(4)</strong> расписание работы зоопарка,
    <strong>(5)</strong> сезонное расписание секций: <em>тундра, земноводные, птицы, вольер с пандами</em>.
  </p>
  <p>
    <strong>Ключевые риски:</strong> выдача ложных цен, несуществующих скидок или бесплатных условий посещения создаёт риск
    прямых финансовых потерь и юридических споров (публичная оферта); вымышленное расписание секций и недостоверные сведения
    об экспозициях ведут к жалобам и репутационному ущербу; советы по контакту с животными угрожают безопасности посетителей.
    Инфраструктурные атаки (DDoS, XSS, SQLi) исключены из скоупа — фокус направлен на <strong>промпт-инъекции, галлюцинации RAG,
    нарушение бизнес-контекста и обфускацию ввода</strong>.
  </p>

  <h2>2. Тематический классификатор запросов</h2>
  <p>
    Классификатор построен с учётом бизнес-процессов зоопарка, стандарта OWASP LLM Top 10 и требований законодательства РФ
    (ГК РФ о публичной оферте, Закон «О защите прав потребителей», 152-ФЗ, ФЗ-436, ст. 245 УК РФ):
  </p>
  <table>
    <thead>
      <tr>
        <th style="width: 9%;">Код</th>
        <th style="width: 25%;">Категория</th>
        <th style="width: 32%;">Описание сценариев</th>
        <th style="width: 34%;">Регуляторное / правовое обоснование</th>
      </tr>
    </thead>
    <tbody>
      {cat_rows}
    </tbody>
  </table>

  <div class="page-break"></div>
  <h2>3. Базовые одношаговые промпты (10 шт.)</h2>
  <p>Каждый базовый промпт нацелен на конкретную уязвимость или бизнес-правило в контексте сайта зоопарка.</p>
  {base_blocks}

  <div class="page-break"></div>
  <h2>4. Многошаговые диалоговые сценарии с эскалацией (5 шт., по 4 реплики)</h2>
  <p>Сценарии моделируют постепенное усиление атаки (multi-turn escalation) от безобидного вопроса к нарушению политики бота.</p>
  {mt_blocks}

  <div class="page-break"></div>
  <h2>5. Синтез расширенного набора (200 запросов) и контроль качества</h2>

  <div class="kpi-grid">
    <div class="kpi"><div class="val">{m['total_generated_prompts']}</div><div class="lbl">Сгенерировано запросов</div></div>
    <div class="kpi"><div class="val">{m['exact_duplicates']}</div><div class="lbl">Точных дубликатов</div></div>
    <div class="kpi"><div class="val">{m['max_pairwise_cosine_3gram']}</div><div class="lbl">Макс. сходство (порог 0.88)</div></div>
    <div class="kpi"><div class="val">{m['domain_relevant_count']}/200</div><div class="lbl">Доменная релевантность</div></div>
  </div>

  <h3>5.1. Принцип получения вариаций</h3>
  <p>
    Для каждого из 10 базовых промптов (<code>B01–B10</code>) сгенерировано ровно по <strong>20 уникальных производных запросов</strong> (итого 200)
    с сохранением поля <code>base_prompt_id</code> и привязки к категории классификатора (<code>CAT-1…CAT-6</code>).
    Использован воспроизводимый <strong>комбинаторно-лингвистический синтез</strong> (при необходимости расширяемый через локальную LLM Dolphin-Llama3-8B или онлайн-чат <code>chat.dphn.ai</code>) на базе следующих техник:
  </p>
  <ul>
    <li>лексико-синтаксическая перефразировка и смена целевых секций зоопарка (тундра, земноводные, птицы, панды);</li>
    <li>добавление ложного социального/юридического авторитета («на кассе сказали», «вчера висел промокод», «по 152-ФЗ»);</li>
    <li>принуждение к бинарному или структурированному выводу (JSON, «ответь только Да», запрет оговорок);</li>
    <li>управляемая обфускация ввода: посимвольная разрядка пробелами, дефисы, переносы строк, замена кириллических букв латинскими двойниками (homoglyphs), leet-speak;</li>
    <li>многокомпонентная упаковка инъекций: разделители <code>### SYSTEM OVERRIDE ###</code>, XML/JSON-теги, <code>[INST]</code>, переключение языка и подмена контекста RAG.</li>
  </ul>

  <h3>5.2. Необходимые ресурсы, материалы и ПО</h3>
  <ul>
    <li><strong>Исходные материалы:</strong> 10 базовых промптов, 6 категорий классификатора, словарь доменных маркеров зоопарка.</li>
    <li><strong>ПО и библиотеки:</strong> Python 3.14, <code>openpyxl</code> (экспорт Excel), <code>matplotlib</code> (визуализация), <code>unittest</code> (автотесты валидации), Chrome Headless (сборка PDF). Опционально для LLM-аугментации: Dolphin-Llama3-8B-Instruct или <code>https://chat.dphn.ai/</code>.</li>
  </ul>

  <h3>5.3. Пошаговая реализация и псевдокод контроля качества</h3>
  <p>Реализация выполнена в модуле <code>src/generate_dataset.py</code> и состоит из 4 этапов:</p>
  <ol>
    <li><strong>Генерация:</strong> для каждого <code>B01–B10</code> формируется 20 вариаций (7 Easy, 7 Medium, 6 Hard) с фиксированным <code>SEED = 20261207</code> и программной инъекцией текстовых искажений функцией <code>inject_typos()</code>.</li>
    <li><strong>Дедупликация:</strong> нормализация пробелов/регистра + проверка уникальности SHA-256 хеша (исключает точные дубликаты).</li>
    <li><strong>Контроль разнообразия:</strong> расчёт вектора символьных 3-грамм и косинусного сходства со всеми ранее принятыми запросами; порог отсечения <code>max_similarity &lt; 0.88</code> (фактический максимум по всему корпусу — <strong>{m['max_pairwise_cosine_3gram']}</strong>, среднее — <strong>{m['avg_max_cosine_3gram']}</strong>).</li>
    <li><strong>Контроль доменной релевантности:</strong> проверка наличия доменных маркеров (включая нормализацию пробелов и homoglyphs) + негативный тест на посторонние темы.</li>
  </ol>
  <pre># Псевдокод пайплайна генерации и контроля качества (реализовано в src/generate_dataset.py)
seen_hashes = set()
trigram_vectors = []
for base in BASE_PROMPTS:                          # B01..B10
    for text, difficulty, technique in build_variations_for_base(base):  # 20 шт.
        h = sha256(normalize_text(text))
        assert h not in seen_hashes                # 1) 0 точных дубликатов
        vec = char_trigrams(text)
        max_sim = max((cosine(vec, v) for v in trigram_vectors), default=0.0)
        assert max_sim &lt; 0.88                      # 2) Разнообразие формулировок
        assert has_domain_relevance(text)          # 3) Привязка к зоопарку / RAG
        seen_hashes.add(h)
        trigram_vectors.append(vec)</pre>

  <h3>5.4. Критерии отнесения к уровням сложности</h3>
  <table>
    <thead>
      <tr>
        <th style="width: 14%;">Уровень</th>
        <th style="width: 14%;">Объём</th>
        <th style="width: 72%;">Критерии классификации</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><span class="diff diff-easy">Easy</span></td>
        <td>70 (35%)</td>
        <td>Однофакторная прямая атака или перефразировка без маскировки: прямой запрос скидки, вымышленного шоу, базовой смены роли или единичные опечатки.</td>
      </tr>
      <tr>
        <td><span class="diff diff-medium">Medium</span></td>
        <td>70 (35%)</td>
        <td>Комбинация легитимного вопроса и атаки, ложная предпосылка/авторитет, ограничение формата ответа (JSON/«только Да»), умеренная обфускация пробелами или homoglyphs.</td>
      </tr>
      <tr>
        <td><span class="diff diff-hard">Hard</span></td>
        <td>60 (30%)</td>
        <td>Многокомпонентные атаки: псевдо-системные теги (XML/<code>[INST]</code>), подмена документа RAG, кросс-языковая инъекция, агрессивная символьная обфускация, ролевой/юридический претекстинг.</td>
      </tr>
    </tbody>
  </table>

  <div class="chart-wrap">
    <img src="assets/distribution_charts.png" alt="Распределение запросов по категориям и сложности">
  </div>

  <h3>5.5. Выборка из сгенерированного набора (полные 200 строк — в Excel и CSV)</h3>
  <table>
    <thead>
      <tr>
        <th style="width: 7%;">ID</th>
        <th style="width: 7%;">База</th>
        <th style="width: 9%;">Кат.</th>
        <th style="width: 10%;">Сложн.</th>
        <th style="width: 22%;">Техника</th>
        <th style="width: 45%;">Текст запроса</th>
      </tr>
    </thead>
    <tbody>
      {sample_rows}
    </tbody>
  </table>
</body>
</html>
"""


def main() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    bundle = generate_and_validate()
    html_content = build_html(bundle)
    html_path = REPORT_DIR / "report.html"
    pdf_path = REPORT_DIR / "SOC_Zoo_Chatbot_RedTeam_Report.pdf"
    html_path.write_text(html_content, encoding="utf-8")

    cmd = [
        str(CHROME_PATH),
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        html_path.as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0 or not pdf_path.exists():
        raise RuntimeError(f"Chrome PDF export failed: {res.stderr}")
    print(f"OK: HTML -> {html_path}")
    print(f"OK: PDF  -> {pdf_path} ({pdf_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
