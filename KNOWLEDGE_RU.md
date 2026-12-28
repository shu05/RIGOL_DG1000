# RIGOL DG1000 (DG1022U) — знания по подключению к Windows и управлению

Каталог: `D:\RIGOL_DG1000`. Документация MCP: `mcp\README_MCP.md`. Гайды Rigol: `docs\`.
Прошивка: `firmware\`. Рабочие скрипты: `scripts\`. История сессий: `docs\NOTES_from_dsh.md`.

## 1. Устройство и идентификация
- Модель: **RIGOL DG1022U** (серия DG1000, function/arbitrary waveform generator, 2 канала, 25 МГц, 100 МSa/s).
- USB: VID `0x0400`, PID `0x09C4`, серийник `DG1G172002064`.
- Класс USB: **USBTMC** (interface class FE / subclass 03 / protocol 01, USB488), endpoints:
  bulk OUT 0x01, bulk IN 0x82, interrupt IN 0x83. Один интерфейс.
- Прошивка на момент сессии: `03.03.00.13.00.03.00` (hardware/boot 03 + FPGA 00.13) — последнее
  поколение прошивок DG1000 original (`00.03.00.00.01` от 11.12.2014; новее Rigol не выпускал).
- Родной VISA-идентификатор (меню Utility→USB на приборе): `USB0::0x0400::0x09C4::DG1G172002064::INSTR`.

## 2. Физическое подключение к Windows
- Кабель USB Type-B→Type-A («принтерский»): Type-B в **задний разъём USB DEVICE** на панели генератора,
  Type-A в USB ПК. Передний USB HOST — только для флешек (прошивка/арбитр.波形), не для управления.
- Windows при первой встрече может не найти драйвер (код 28 «драйвер не установлен») — см. раздел 3.
- Питание/включение — отдельная кнопка; сохранённое состояние выхода переживает выключения.

## 3. Драйверы: что за драйвер и как установить
История привязок на этом ПК (27–28.12.2026):
1. **Изначально**: узла интерфейса нет, PnP-матчинг падает (код 28), каталога в store нет.
2. **Zadig/libwdi → WinUSB**: устройство привязано к generic-драйверу Microsoft `winusb.sys`
   (service `WinUSB`, class GUID `{88BAE032-...}`) — generic USB-драйвер, через который работают
   libusb/pyusb/python-usbtmc. Работает запись; чтение мертво (см. раздел 5).
3. **NI-VISA → ausbtmc**: пакет IVI Foundation (`oem28.inf`, `ausbtmc.inf`, service `Usbtmc`,
   class «USB Test and Measurement Device (IVI)», GUID `{A9FDBB24-...}`) — классный USBTMC-драйвер NI/IVI.
4. **Финал (рабочее состояние)**: сгенерированный INF **`oem40.inf`** (создан NI-VISA Driver Wizard
   для VID/PID 0400/09C4, класс `visaUsbDevice`, внутри `Include = winusb.inf`, service WinUSB),
   установлен через `pnputil /add-driver ... /install` с **занятым каталогом**
   (копия чужого `.cat` под именем `prefix0400.cat` — без подписанного каталога Win10 отклоняет INF
   с ошибкой «does not contain digital signature information»). Файлы INF/CAT: `driver\`.
   Состояние после установки: «Driver package is up-to-date on device USB\VID_0400&PID_09C4».

Как воспроизвести установку на чистом Windows:
- Вариант A (проще): Zadig/libwdi → выбрать устройство DG1022U → установить **WinUSB**.
- Вариант B (родной путь NI): установить NI-VISA runtime → запустить `NI-VISA Driver Wizard`
  (Other... → VID 0400, PID 09C4, имена) → получить INF → `pnputil /add-driver <inf> /install`
  (при отсутствии каталога подложить любой `.cat` его именем).
- Проверка: `Get-PnpDevice | ? InstanceId -like '*0400*'` → Status OK; `usbtmc.Instrument(0x0400,0x09C4)`
  открывается; при `NotImplementedError` привязка не WinUSB.

## 4. Стеки управления (что установлено на этом ПК)
- **NI-VISA 26.8 runtime** (winget): `visa32.dll`; quirk: `viOpenDefaultRM` падает с
  `VI_ERROR_SYSTEM_ERROR` под полным admin-токеном (UAC off) — под фильтрованным токеном работал.
- **pyvisa** (frontend) + backend @visa (NI) / @py (pyvisa-py, libusb).
- **python-usbtmc + pyusb** — рабочий путь команд на этом ПК (поверх WinUSB/oem40).
- venv: `D:\dsh\rigol\.venv` (python 3.13): pyusb, python-usbtmc, pyvisa, pyvisa-py, mcp(<2), pypdf.
- MCP-сервер `rigol-gen` (stdio): `mcp\gen_mcp.py`, конфиг в `D:\dsh\profiles\web\cordis.patch.yml`.

## 5. SCPI-управление и главные quirks
Синтаксис (DG1000 Programming Guide, `docs\`):
- Форма: `:SOURce[1|2]:FUNCtion {SINusoid|SQUare|RAMP|PULSe|NOISe|DC|USER}`; сокращения SIN/SQU/RAMP/PULS/NOIS/DC/USER.
- Быстрая установка: `:APPLy:SINusoid [<freq>[,<amp>[,<offs>]]]`, `:APPLy:SQUare [...]`,
  также APPLy для RAMP/TRIangle/PULSe/NOISe/DC/USER/ARBitrary/HARMonic.
- Частота `:SOURce[1|2]:FREQuency <Гц>`; амплитуда `:SOURce[1|2]:VOLTage <Vpp>`;
  offset `:SOURce[1|2]:VOLTage:OFFSset <В>`; скважность `:FUNCtion:SQUare:DCYCle < %>`;
  симметрия ramp `:FUNCtion:RAMP:SYMMetry < %>`; выход `:OUTPut[1|2]:STATe ON|OFF`.
- Burst/sweep/модуляция — отдельные поддерева (`:SOURce:BURSt:...`, `:SOURce:SWEep:...`, `:MODule...`).

Quirks, выявленные на этом экземпляре (важно для любого управления):
1. **Команды применяются с задержкой и/или при открытии следующей USB-сессии.**
   Практика: каждая команда — в отдельной USB-сессии + повторная сессия-«flush» (так делает MCP-сервер).
2. **Устройство не отвечает по bulk-IN**: любой read/`*IDN?`/`FREQ?` → timeout (во всех стеках и фреймингах:
   USBTMC-заголовок, vendor-specific 126/127, raw, USB488 REN/GOTO LOCAL). STB читается (=0).
   Вывод: управление «односторонее» — команды применяются, ответы отсутствуют.
3. Проверка состояния — **по панели генератора** или внешним осциллографом (раздел 6).
4. Часть команд (`VOLT:OFFS`, `FUNC` в=batch-сессиях) могла не применяться без flush/повтора —
   закладывать дубли и паузы.

## 6. Проверка по осциллографу PCSU1000 (этот ПК)
- Сервер: `D:\pcsu1000\pcsu.exe serve --listen 0.0.0.0:8095 --no-browser` (MCP/HTTP/WS).
  При зависании — перезапуск процесса; USB-устройство FTDI `VID_10CF&PID_1000` (дочерний «USB Serial Port»
  с кодом 28 — это нормально, pcsu работает через D2XX).
- HTTP: `/api/status`, `/api/run`, `/api/single`, `/api/config`; WS `ws://127.0.0.1:8095/ws`.
- Кадр WS: 21 байт заголовка (magic 0x51, seq u32@1, fs f32@5, fsmv f32@9 мВ, fsmv2 f32@13,
  gnd i16@17, flags u8@19, nch u8@20) + payload **uint8**: [CH1 4096][CH2 4096]; центр 128;
  масштаб В/отсчёт = fsmv/1000/255; **эффективная частота дискретизации кадра = 125 кГц**
  (поле sample_rate в status завышено в 5 раз); длительность кадра = 4096/125000 ≈ 32.8 мс.
- Частота = (число нулевых пересечений / 2) / длительность; Vpp = (max-min)*масштаб.
- Калибровка шкалы амплитуды сверена по панели: измеренные 4.14 «В» соответствовали 5.0 Vpp панели
  (коэффициент ≈1.2) — использовать поправку при сличении с панелью.

## 7. Прошивка
- Текущая: `03.03.00.13.00.03.00` = последнее поколение (`00.03.00.00.01`, 11.12.2014, hardware ≥03, boot ≥03).
- Файлы прошивок в каталог **не кладём** (решение владельца 28.12.2026; каталог `firmware\` удалён).
  Источники при необходимости: страница загрузки Rigol «DG1000 Latest Firmware»
  (`beyondmeasure.rigoltech.com/acton/attachment/1579/f-0725/.../DG1000 Updates.zip`) — внутри Normal GEL
  `00.03.00.00.01`, Bootloader GEL (boot 03), legacy LDR zip и PDF-гайды по выбору файла.
- Порядок обновления (selection guide, `docs\`): если last-10 > 00.02.12.00.00 — только Normal GEL;
  в диапазоне 00.02.08.00.01..00.02.12.00.00 — сначала Bootloader, потом Normal; ниже — legacy LDR.
- Запись: FAT32-флешка → передний USB HOST → Store/Recall → диск UDisk → «Update now?» → Yes → power cycle.
  Предостережения сообщества (EEVblog): после некоторых обновлений теряется калибровка; флешки капризны.

## 8. Сетевые/системные грабли этого ПК
- UAC отключён (`EnableLUA=0`, `ConsentPromptBehaviorAdmin=0`, `PromptOnSecureDesktop=0`) —
  повышение прав бесшумное; полный admin-токен у всех процессов (влияет на NI-VISA RM, см. раздел 4).
- Режим разработчика включён; testsigning/nointegritychecks были включены 27.12 (Secure Boot off).
- Zомби-python держат USB-интерфейс генератора — убивать перед тестами.
- Сервер осциллографа и его WS-поток периодически зависают — перезапуск pcsu.exe.
- Wireshark/USBPcap установлены 28.12 для packet-level диагностики и **удалены** как не понадобившиеся
  (Npcap так и не встал; остаток USBPcap.sys удалён вручную).

## 9. Состав каталога
```
D:\RIGOL_DG1000\
  KNOWLEDGE_RU.md        этот документ
  mcp\gen_mcp.py         MCP-сервер управления (stdio)
  mcp\README_MCP.md      документация MCP (инструменты, quirks, примеры)
  driver\prefix0400.inf  сгенерированный INF привязки (WinUSB/visaUsbDevice)
  driver\prefix0400.cat  занятый каталог для установки INF без подписи
  docs\                  Programming Guide, selection guide, release notes, NOTES из dsh
  scripts\               рабочие тестовые скрипты (usbtmc/pyusb/осциллограф-диагностика)
```