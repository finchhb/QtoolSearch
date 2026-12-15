# Внешняя память и навыки агента

Этот проект использует три внешних инструмента для агентов, действующих во всех проектах:

## 1. Gbrain — внешняя долговременная память

[gbrain](https://github.com/garrytan/gbrain) хранит решения, контекст и обсуждения в формате Markdown с wikilinks и frontmatter, делая их доступными через MCP-сервер для любого подключённого агента (Claude Code, Codex, Cursor и др.).

**Начальные страницы в памяти:**
- `projects/QtoolSearch.md` — обзор проекта, стек, ключевые файлы, endpoints API
- `projects/QtoolSearch-bugs.md` — лог багов и исправлений
- `projects/QtoolSearch-build.md` — инструкции по запуску и сборке .exe
- `branches/finchhb-patch-1.md` — информация о ветке и最近 коммитах

**МCP конфиг:** `.mcp/gbrain.json`

**Команды:** `gbrain search <query>`, `gbrain think <query>`, `gbrain import <path>`

---

## 2. Gstack — навыки для агентов (review, QA, guard, ship)

[gstack](https://github.com/garrytan/gstack) — набор навыков для агентов, который помогает отправлять код, которому можно доверять: ревью, QA, защита от деструктивных команд, PR с доказательствами.

**Установлено:** `~/.claude/skills/gstack`, настроено для Codex (Core-10 pack, версия 1.108.0.0)

**Ключевые навыки (Core-10):**
- `/review` — читает изменения на предмет багов, проходящих CI и ломающих продакшен
- `/gstack-ship` — запускает тесты, панель ревью, проверку docs, открывает PR
- `/qa` — тестирует сайт, API, CLI; воспроизводит баги, добавляет регрессионные тесты
- `/office-hours` — для новых идей, толкает на оформление design doc перед кодом
- `/autoplan` — run plan reviews (CEO, design, DX, eng) в одном одобрении
- `/careful` — предупреждает перед деструктивными командами

**Использование:** начните с `/review` на существующей ветке или `/gstack-ship` когда готовы к доставке.

---

## 3. OpenAI Cookbook — паттерны для надёжных агентов

[OpenAI Cookbook](https://developers.openai.com/cookbook) — рецепты и примеры для создания надёжных агентов на базе OpenAI API.

**Ключевые паттерны, применяемые в этом проекте:**
- **Building Reliable Agents with Memory and Compaction** — agents_sdk/building_reliable_agents_memory_compaction.md
- **Context Engineering - Short-Term Memory Management with Sessions** — agents_sdk/session_memory.md
- **Context Engineering for Personalization** — agents_sdk/context_personalization.md
- **Build iterative repair loops with Codex** — codex/build_iterative_repair_loops_with_codex.md
- **Moving from OpenAI Evals to Promptfoo** — evaluation/moving-from-openai-evals-to-promptfoo.md
- **Modernizing your Codebase with Codex** — codex/code_modernization.md

**Где применять:**
- Repair loops — при исправлении багов в QtoolSearch (HSS материал, ссылки на каталог, не-JSON ответы)
- Memory + compaction — для hraneия контекста обучения парсера и ответов технолога
- Evals/Promptfoo — для валидации training_examples.csv (scripts/eval_training.py)

---

## Что хранить в памяти (gbrain)

- Архитектурные решения по QtoolSearch (рефакторинг, endpoints, UI)
- Найденные баги и способы их исправления (HSS материал, ссылки на каталог, не-JSON ответы API)
- Инструкции по сборке .exe (PyInstaller specs, Inno Setup)
- Данные о прайс-листах (Rinscom URL, автосинхрон)
- Ответы технолога и примеры обучения парсера
- Gstack навыки, использованные в проекте и результаты ревью/QA
- OpenAI Cookbook паттерны, применённые к проекту
