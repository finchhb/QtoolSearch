# Gbrain — внешняя память агента

Этот проект использует [gbrain](https://github.com/garrytan/gbrain) как внешнюю долговременную память для агентов.
Gbrain хранит решения, контекст и обсуждения в формате Markdown с wikilinks и frontmatter, делая их доступными
через MCP-сервер для любого подключённого агента (Claude Code, Codex, Cursor и др.).

## Быстрый старт

### 1. Инициализация gbrain

```bash
# Убедитесь, что bun доступен
which bun

# Инициализировать локальный brain в корне проекта
gbrain init .gbrain

# Подключить gbrain как MCP-сервер для Claude Code (рекомендуется)
gbrain setup claude-code
```

### 2. Подключение через MCP конфигурацию

Файл `.mcp/gbrain.json` содержит конфигурацию MCP-сервера. Добавьте её в конфиг вашего MCP-клиента:

```json
{
  "mcpServers": {
    "gbrain": {
      "command": "bunx",
      "args": ["github:garrytan/gbrain#stable", "mcp", "serve"],
      "env": {
        "GBRAIN_DIR": "./.gbrain",
        "GBRAIN_NO_TELEMETRY": "1"
      }
    }
  }
}
```

### 3. Проверка работы

```bash
gbrain search "QtoolSearch"
gbrain backlinks <slug>
```

## Что хранить в памяти

- Архитектурные решения по QtoolSearch (рефакторинг, endpoints, UI)
- Найденные баги и способы их исправления (HSS материал, ссылки на каталог, не-JSON ответы API)
- Инструкции по сборке .exe (PyInstaller specs, Inno Setup)
- Данные о прайс-листах (Rinscom URL, автосинхрон)
- Ответы технолога и примеры обучения парсера

## Команды

| Команда | Назначение |
|---------|------------|
| `gbrain init <dir>` | Инициализировать новый brain |
| `gbrain import <path>` | Импортировать Markdown-папку |
| `gbrain search <query>` | Поиск по памяти |
| `gbrain think <query>` | Синтез ответа с использованием памяти |
| `gbrain backlinks <slug>` | Обратные ссылки на страницу |

## См. также

- [gbrain docs](https://github.com/garrytan/gbrain/tree/master/docs)
- [MCP client guides](https://github.com/garrytan/gbrain/blob/master/docs/mcp/README.md)
