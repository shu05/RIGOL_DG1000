# MCP-сервер `rigol-gen` — документация

Назначение: управление генератором **RIGOL DG1022U** (серия DG1000) по USB из агентов/клиентов MCP.
Файл сервера: `D:\RIGOL_DG1000\mcp\gen_mcp.py` (FastMCP v1, транспорт **stdio**).
Python: `D:\dsh\rigol\.venv\Scripts\python.exe` (venv: pyusb, python-usbtmc, pyvisa, pyvisa-py, mcp<2).
Стек USB: `python-usbtmc` поверх привязки **WinUSB** (driver package `oem40.inf`, service `WinUSB`).

## Подключение к DSH (конфиг)

Запись в `D:\dsh\profiles\web\cordis.patch.yml`:

```yaml
- insert:
    - id: mcp-rigol-gen
      name: '@deepseek-ai/dsh-mcp-client'
      config:
        serverName: rigol-gen
        transport: stdio
        command: 'D:\dsh\rigol\.venv\Scripts\python.exe'
        args:
          - 'D:\RIGOL_DG1000\mcp\gen_mcp.py'
        failOnStartupError: false
```

После правки конфига нужен перезапуск dsh web — иначе инструменты не появятся в схеме сессии.
Проверка сервера без DSH (stdio JSON-RPC):

```powershell
# initialize -> notifications/initialized -> tools/list -> tools/call
# (пример был выполнен 28.12.2026: serverInfo rigol-gen, 6 инструментов, tools/call ok)
```

## Инструменты

| Инструмент | Параметры | Что делает |
|---|---|---|
| `rigol_apply` | `shape` (sin\|square\|ramp\|tri\|pulse\|noise\|dc\|user\|arb\|harm), `freq` (Гц), `volt` (Vpp), `offs` (В), `ch` (1\|2) | Быстрая установка формы+параметров одной командой `APPLy:<FORM> [f,v,o]` |
| `rigol_set` | `func` (SIN\|SQU\|RAMP\|PULS\|NOIS\|DC\|USER или полные имена), `freq`, `volt`, `offs`, `duty` (% скважность меандра), `sym` (% симметрия ramp), `ch` | Раздельная установка параметров (`:SOURn:FUNC/FREQ/VOLT/VOLT:OFFS/FUNC:SQUare:DCYCle/FUNC:RAMP:SYMMetry`) |
| `rigol_outp` | `on` (bool), `ch` | `:OUTPn:STATe ON/OFF` |
| `rigol_query` | `cmd`, `timeout` | Произвольный SCPI-запрос + попытка чтения ответа (ожидаем `TMO` — устройство не отвечает) |
| `rigol_idn` | — | Запрос `*IDN?` (ожидаем молчание) |
| `rigol_state` | — | Кэш последних отправленных команд этого сервера |

Все инструменты возвращают `{"ok": true, "sent": [...]}` либо `{"ok": false, "error": "..."}`.

## Особенности прошивки/USB, учтённые в сервере

1. **Команды применяются с задержкой и/или при открытии следующей USB-сессии.**
   Поэтому каждая команда отправляется в своей сессии и дублируется повторной сессией (flush).
2. **Устройство не отвечает на запросы по bulk-IN** (все стеки: NI-VISA, pyvisa-py, libusb):
   `read` всегда таймаутит. Проверка состояния — по панели генератора или внешнему осциллографу.
3. **Зомби-python**: перед открытием устройства убивать зависшие python-процессы этого venv
   (`Get-Process python | ? Path -like '*rigol*' | Stop-Process -Force`) — интерфейс USBTMC/WinUSB
   держит один handle.
4. Привязка устройства: если `usbtmc.Instrument(...)` падает с `NotImplementedError` —
   устройство привязано не к WinUSB; см. `D:\RIGOL_DG1000\KNOWLEDGE_RU.md` (раздел драйверов).

## Примеры вызовов (JSON-RPC tools/call)

```json
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"rigol_apply","arguments":{"shape":"square","freq":50000,"volt":3,"offs":0}}}
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"rigol_outp","arguments":{"on":true,"ch":1}}}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"rigol_query","arguments":{"cmd":":SOUR1:FREQ?","timeout":2}}}
```

## Troubleshooting

- `NotImplementedError` при open — неверная привязка USB (нужен WinUSB/oem40).
- Все записи «успешны», но состояние не меняется — quirks п.1: ждать/делать flush, проверять панелью/осциллографом.
- Сервер не отвечает в DSH — перезапустить dsh web; проверить stdio-тестом (см. выше).
- Осциллограф для подтверждения: `D:\pcsu1000` (PCSU1000, сервер `pcsu.exe serve --listen 0.0.0.0:8095 --no-browser`);
  парсинг кадров и калибровки — в `KNOWLEDGE_RU.md`.

Связанные документы: `D:\RIGOL_DG1000\KNOWLEDGE_RU.md` (полные знания), `D:\RIGOL_DG1000\docs\` (гайды Rigol).