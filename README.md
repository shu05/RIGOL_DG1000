# RIGOL DG1000 (DG1022U) — управление генератором с Windows

[English] Knowledge base, Windows drivers, SCPI control scripts and an MCP
server for the RIGOL DG1000-series function/arbitrary waveform generator
(DG1022U), controlled over USB (USBTMC/SCPI).

База знаний и инструменты для управления генератором **RIGOL DG1022U**
(серия DG1000, 2 канала, 25 МГц, 100 МSa/s) с Windows по USB:
identification, WinUSB/USBTMC-драйверы, SCPI-команды и quirks, рабочие
скрипты и MCP-сервер для агентов.

## Состав репозитория

| Путь | Что там |
|---|---|
| `KNOWLEDGE_RU.md` | главная база знаний: идентификация USB, драйверы, стеки управления, SCPI-quirks, история сессий |
| `docs/` | заводские гайды RIGOL (Programming Guide, firmware update/release notes) + заметки из сессий |
| `driver/` | сгенерированный INF/CAT (`prefix0400.*`) для привязки VID_0400&PID_09C4 через pnputil |
| `scripts/` | рабочие скрипты на Python (демо, управление каналами, staged-рендер, vendor-тест) |
| `mcp/` | MCP-сервер `rigol-gen` (stdio, `gen_mcp.py`) + его README |

## Идентификация устройства

- USB VID `0x0400`, PID `0x09C4`, класс USBTMC (interface class FE/03/01, USB488)
- endpoints: bulk OUT `0x01`, bulk IN `0x82`, interrupt IN `0x83`
- VISA-идентификатор: `USB0::0x0400::0x09C4::<серийник>::INSTR`
- кабель: Type-B в задний разъём **USB DEVICE** на приборе, Type-A в USB ПК
  (передний USB HOST — только для флешек)

## Быстрый старт

### 1. Драйвер (выбрать один путь)

- **A (проще):** Zadig/libwdi → устройство DG1022U → установить **WinUSB**.
- **B (родной NI-путь):** NI-VISA runtime → NI-VISA Driver Wizard (Other...,
  VID 0400, PID 09C4) → получить INF → `pnputil /add-driver <inf> /install`
  (при отсутствии каталога подложить любой `.cat` его именем; в репозитории
  лежит готовая пара `driver/prefix0400.inf/cat`).

Проверка: `Get-PnpDevice | ? InstanceId -like '*0400*'` → Status OK.

### 2. Окружение Python

```
python -m venv .venv
.venv\Scripts\pip install pyusb python-usbtmc pyvisa pyvisa-py mcp pypdf
```

### 3. Команды SCPI (кратко)

- форма: `:SOURce[1|2]:FUNCtion {SINusoid|SQUare|RAMP|PULSe|NOISe|DC|USER}`
- быстрая установка: `:APPLy:SINusoid <freq>[,<amp>[,<offs>]]`
- частота/амплитуда/offset: `:SOURce[1|2]:FREQuency`, `:VOLTage`, `:VOLTage:OFFSset`
- выход: `:OUTPut[1|2]:STATe ON|OFF`
подробно и с quirks — в `KNOWLEDGE_RU.md` и `docs/DG1000_ProgrammingGuide_EN.pdf`.

### 4. MCP-сервер для агентов

`mcp/gen_mcp.py` — stdio MCP-сервер `rigol-gen` поверх python-usbtmc;
пример подключения описан в `mcp/README_MCP.md`.

## Лицензия данных

Гайды RIGOL (`docs/*.pdf`) принадлежат RIGOL; знания и скрипты — из рабочих
сессий на Windows 10 (аппаратная часть проверена на DG1022U, серийник
DG1G172002064, прошивка 03.03.00.13).