# Agent Reliability

**Слой проверок и памяти для ИИ-агентов, пишущих код.**
Не даёт агенту говорить «готово» без проверки, повторять уже исправленные ошибки и молча
менять собственные правила.

Python 3.9+ · только стандартная библиотека · без зависимостей · локальные файлы · без обращений к LLM.

> English version: [README.md](README.md)

## Зачем

Кодирующие агенты оптимистичны: отчитываются об успехе без запуска кода, забывают вчерашние
ошибки (каждая сессия с чистого листа), а файлы памяти можно незаметно изменить или потерять.
Правила в промпте помогают, но правило, которое нельзя проверить командой, — это пожелание.

Пакет — это слой принуждения вокруг агента: маленький, детерминированный, проверяемый.

| Проблема | Модуль | Что обеспечивает |
|---|---|---|
| Повтор одной ошибки / уроки не запоминаются | `ErrorJournal` | Активные правила 10–20, архив, схлопывание похожих |
| «Готово» без доказательств; нет бэкапа | `EditGate` | бэкап → правка → компиляция/прогон → аудит → откат |
| Правила/память молча изменили или потеряли | `IntegrityGuard` | снимок манифеста, обнаружение подмены, хэш-цепочка, восстановление |

## Демо за минуту

```bash
cd agent-reliability
python examples/demo.py
```

Демо имитирует агента, правящего функцию с ошибкой: фиксирует ошибку как правило, проходит
гейт (ошибочная правка валит проверку → откат → исправленная проходит), затем «порча» памяти
обнаруживается и восстанавливается из истории с хэш-цепочкой.

## Установка

```bash
pip install agent-reliability-core        # с PyPI
# или из репозитория:
pip install -e .
# или без установки:
set PYTHONPATH=src        # PowerShell: $env:PYTHONPATH="src"
python -m agent_reliability --help
```

Имя импорта осталось `agent_reliability`; имя дистрибутива на PyPI —
`agent-reliability-core` (имя `agent-reliability` уже занято на PyPI).

## Быстрый старт (CLI)

```bash
# 1. Журнал ошибок — записать исправленную ошибку как правило
python -m agent_reliability journal add --root . --cat code \
  --symptom "AttributeError after refactor" \
  --cause "renamed field, stale reference" \
  --rule "after renaming a field, grep all references and run tests"

python -m agent_reliability journal load --root .      # активные правила
python -m agent_reliability journal compact --root .   # схлопнуть похожие, окно 10-20

# 2. Гейт правок — бэкап, правка, проверка, аудит
python -m agent_reliability gate begin  --root . --file app.py
# ... правка app.py ...
python -m agent_reliability gate verify --root . --file app.py --run "python check.py"
python -m agent_reliability gate audit  --root .        # rc=0 => чисто
python -m agent_reliability gate rollback --root . --file app.py   # если не прошло

# 3. Целостность и история защищённых файлов
python -m agent_reliability guard snapshot --root . --watch AGENTS.md --watch memory
python -m agent_reliability guard verify --root .
python -m agent_reliability guard history-save --root . --watch AGENTS.md --watch memory --note "after edit"
python -m agent_reliability guard history-verify --root .
python -m agent_reliability guard history-restore --root . --index 0 --to restored/
```

## Быстрый старт (Python API)

```python
from agent_reliability import ErrorJournal, EditGate, IntegrityGuard

journal = ErrorJournal(".")
journal.add("code", symptom="...", cause="...", rule="...")
rules = journal.load()          # активные 10–20 правил
journal.compact()               # схлопнуть похожие + архив

gate = EditGate(".")
gate.begin("app.py")
# ... правка app.py ...
result = gate.verify("app.py", run="python check.py")
assert result["ok"], result
assert gate.audit() == []

guard = IntegrityGuard(".", watch=["AGENTS.md", "memory"])
guard.snapshot()
guard.history_save("baseline")
ok, errors, count = guard.history_verify()
```

## Knowledge Vault v0.2 — поиск, правила, экспорт, тренажёр

```bash
# Полнотекстовый поиск через SQLite FTS5 (симптом, причина, правило, где, тип)
python -m agent_reliability journal search --root . --query "AttributeError"
python -m agent_reliability journal search --root . --query "grep" --active-only

# Золотые правила (по умолчанию активные; --all — с архивом) и полный экспорт
python -m agent_reliability journal rules --root . --output rules.md
python -m agent_reliability journal export --root . --output vault.md

# Тренажёр из активных правил по шаблону (LLM не обязателен)
python -m agent_reliability journal trainer --root . --limit 10 --output trainer.md
# Упражнения через LLM (любая команда: промт в stdin, ответ в stdout)
python -m agent_reliability journal trainer --root . --llm-cmd "your-llm-cli" --output trainer.md

# Импорт похожих на исправления коммитов как архивных кандидатов (идемпотентно по sha)
python -m agent_reliability journal from-git --root . --repo . --limit 50

# Импорт кандидатов ошибок/исправлений из JSON-экспорта чатов DeepSeek (эвристика, в архив)
python -m agent_reliability journal from-chat --root . --path D:\chats --limit 20

# Веб-просмотр только для чтения (главная, архив, поиск, запись, /export)
python -m agent_reliability web --root . --host 127.0.0.1 --port 8765
```

Python API: `journal.search("AttributeError")`, `journal.rules()`,
`journal.rules_markdown()`, `journal.export_markdown()`,
`journal.trainer_markdown()`, `journal.trainer_markdown(llm_cmd="...")`,
`journal.from_git(".", limit=50)`, `journal.from_chat(path, limit=20)`.

## Проверяемость, redaction, аудит и политика (0.4.0)

```bash
# Запись с проверяемым источником (quote + source); proposed остаётся в архиве
python -m agent_reliability journal add --root . --cat code --symptom "..." --cause "..." \
  --rule "..." --quote "точная цитата из источника" --source "src.md"

# Подтверждение после ревью (активация требует --confirm)
python -m agent_reliability journal confirm --root . --ids E-001 --confirm
python -m agent_reliability journal use --root . --ids E-001 --count 1
python -m agent_reliability journal reject --root . --ids E-002

# Append-only audit-журнал действий с хэш-цепочкой
python -m agent_reliability audit verify --root .
python -m agent_reliability audit tail --root . --n 20

# Опасные действия требуют явного подтверждения
python -m agent_reliability gate rollback --root . --file mod.py --confirm
python -m agent_reliability guard history-restore --root . --index 0 --to out --confirm
```

В `.agent_reliability/gate_policy.json` можно задать
`{"allowed_verify_commands": ["^python -m unittest"]}` — тогда `gate_verify`
отклонит любую другую команду `run`. Поля журнала, экспорт, тренажёр и детали
аудита проходят через `redact_secrets` (API-ключи/токены/пароли маскируются).

## Как подключить к агенту

Дайте агенту эти правила (DSH-плагин делает это автоматически):

1. **Перед задачей** — загрузи активные правила (`journal load`) и следуй им.
2. **После исправленной ошибки** — запиши симптом/причину/правило (`journal add`). Правила, не истории.
3. **Перед правкой кода** — `gate begin`; после — `gate verify` с реальной командой;
   перед отчётом «готово» — `gate audit` должен быть чистым.
4. **До/после правки памяти или инструкций** — `guard snapshot` / `guard history_save`; проверяй целостность и историю.
5. **Никакого молчаливого успеха** — незакрытый гейт остаётся открытым до исправления или отката.

### Плагин DeepSeek Harness

Host-бандл лежит в [../agent-reliability-dsh](../agent-reliability-dsh): один инструмент
`agent_reliability`, секция промпта + активные правила в контексте, хук `tools/pre-execute`,
который перед `edit`/`write` существующего `.py` автоматически делает бэкап и открывает гейт.

```bash
# В DSH Web: Plugins → Add plugin → выбрать каталог agent-reliability-dsh
```

## Ограничения

- `EditGate` компилирует только Python; для других типов передавайте реальный `--run`.
- `EditGate.audit()` проверяет файлы из состояния гейта, а не весь репозиторий.
- История — локальные файлы с хэш-цепочкой, не замена git; блобы не сжимаются.
- Шифрования/запечатывания пока нет.
- LLM не вызывает: это слой принуждения, к которому агент должен быть подключён.
- `verify` доверяет переданной команде — проверка должна быть осмысленной.

## Дорожная карта

- шифрованный экспорт истории
- настройка хуков по типам файлов (не только .py)
- готовые адаптеры для популярных агент-рантаймов
- отчёт аудита (HTML/JSON)

## Тесты

```bash
set PYTHONPATH=src
python -m unittest discover -s tests -v
python examples/demo.py
```

## Лицензия

MIT — см. [LICENSE](LICENSE).
