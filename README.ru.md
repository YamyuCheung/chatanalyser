# 💬 ChatAnalyser v2 — Умный анализ чатов Telegram с проверкой цитат и гибридным RAG

> Реконструкция веток обсуждений · Фильтрация шума и сворачивание `+1`/`ок` · Ранжирование важности · Гибридный SQLite FTS5 + Vector RAG · Проверенное цитирование `[#msg_id]` · Контролируемая самоэволюция

[🇺🇸 English](README.md) | [🇨🇳 简体中文](README.zh-CN.md) | **🇷🇺 Русский**

[![Live Demo](https://img.shields.io/badge/🚀%20Онлайн%20Демо-Открыть%20в%20браузере-6366F1?style=flat)](https://yamyucheung.github.io/chatanalyser/)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Core](https://img.shields.io/badge/Core-Zero%20pip%20Dependencies-2EA44F)
![License](https://img.shields.io/badge/License-MIT-yellow)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-Support%20Me-FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/yamyucheung)

> **🚀 [Интерактивное демо прямо в браузере → https://yamyucheung.github.io/chatanalyser/](https://yamyucheung.github.io/chatanalyser/)**
> 100% локальная обработка (без сервера): 4 встроенных примера, загрузка `result.json` или **прямой вход в Telegram (QR / телефон / 2FA по WSS)** для выбора чата, реконструкции веток, кликабельных цитат `[#msg_id]` и гибридного поиска.

---

## Ключевые улучшения версии v2.0

- **Два режима загрузки**: безопасный офлайн-импорт официального экспорта Telegram Desktop (`result.json`, без входа в аккаунт) + опциональный живой режим по QR-коду (Telethon).
- **Реконструкция тредов и сжатие шума**: объединяет ответы (`reply_to_msg_id`) в связные ветки и сворачивает односложные подтверждения (`+1`, `ок`, `принято`) в счётчик согласий (`+N agrees`).
- **Ранжирование важности (Salience Ranking)**: приоритет отдаётся сообщениям админов, закреплённым объявлениям, реакциям, решениям, дедлайнам, датам и ссылкам — важные решения из начала чата больше не теряются при обрезке.
- **Гибридный поиск (SQLite FTS5 + векторы RRF)** и **автоматическая проверка цитат `[#msg_id]`**: исключает вымышленные ссылки на сообщения.
- **Универсальный клиент LLM**: локальная **Ollama**, **OpenAI / DeepSeek / OpenRouter / vLLM**, **Claude**, **Gemini** или быстрый офлайн-режим без API-ключа.
- **Бенчмарк `evals/` и движок контролируемой эволюции `evolution/`**: автоматический Tech Radar, регрессионный гейт и генерация PR только при улучшении метрик.

## Быстрый старт

```bash
git clone https://github.com/YamyuCheung/chatanalyser.git
cd chatanalyser

# Мгновенный офлайн-анализ экспорта Telegram (без сторонних зависимостей!)
python3 -m chatanalyser.cli analyze /path/to/result.json --lang ru --offline

# Веб-интерфейс через Docker Compose (http://localhost:7861)
cp env.example .env
docker compose up -d --build

# Запуск тестов и бенчмарка качества
python3 -m unittest discover -s tests -p "test_*.py" -v
python3 -m chatanalyser.cli eval --check-baseline
```

## License

[MIT License](LICENSE). Первоначальная версия архивирована в теге `v1-archive`.
