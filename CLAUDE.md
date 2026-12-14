Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.
---

# Проект art_seed

Харнесс кодинг-агента: динамическая подгрузка скиллов и компакция контекста. Структура описана в README.md.

## Команды

- Установка: `uv sync`
- Тесты: `uv run pytest -q`. Сеть не нужна, LLM подменяет `FakeLLM` из `tests/conftest.py`.
- Линтер: `uv run ruff check . && uv run ruff format --check src tests`
- Бенчмарк: `uv run python bench/run.py ...`. Он тратит токены платного API, поэтому без явной просьбы пользователя его не запускать.

## Инварианты, которые нельзя ломать

1. Префикс промпта стабилен. В системный промпт (`prompts.py`, `skills/render.py`) не попадают даты, пути, счётчики и всё, что меняется между запусками или шагами. Каталог скиллов отсортирован.
2. `tools` не меняется в течение сессии. `ToolRegistry.schemas()` считается один раз. В lazy-режиме новые инструменты открываются через `search_tools` или `load_skill` и вызываются через `use_tool`, массив `tools` не правится.
3. История только дописывается. Старые сообщения переписывает только компакция (`context/`), и делает это редко, сразу пачкой, с запасом по окну. За этим следит тест `test_prompt_prefix_is_stable_across_turns_in_lazy_mode`.
4. История валидна. Assistant-сообщение с `tool_calls` и все его ответы `tool` идут вместе, компакция режет историю только по границе хода. После любой правки истории прогоняйте `assert_valid_history`.
5. Ошибки разделены (`errors.py`). То, что модель может исправить следующим вызовом, поднимается как `ToolError` и уходит ей текстом `Error: ...`. Транспорт и переполнение (`LLMError`, `ContextOverflowError`) обрабатывает харнесс. Прочие исключения означают баг харнесса, их не глушить.
6. Секретов в коде нет, конфигурация читается из env и `.env` (`config.py`).

## Как добавить

- Инструмент в ядро: `tools/<name>.py` с объектом `Tool`, добавить в `CORE_TOOLS` в `factory.py`. Ядро держите маленьким: каждая схема уходит в каждый запрос.
- Скилл: папка `skills/catalog/<name>/` с `SKILL.md` (frontmatter `name` и однострочный `description`, тело с инструкциями) и при необходимости `tools.py` со списком `TOOLS`. Пути пропускайте через `resolve_in_workdir`, shell-команды через `run_shell`.
- Провайдер LLM: если он OpenAI-совместимый, хватит env-переменных. Иначе нужен класс с методом `complete(...)`, как у протокола `LLMClient`, который передаётся в `create_agent(llm=...)`.
- Новое поведение покрывается тестом на `FakeLLM`. Python 3.13, ruff (лимит строки 120).
