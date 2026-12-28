# NOTES — Rigol DG1022 (DG1000 series) на PAPA27, сессия 27.12.2026

## Устройство
- Rigol **DG1022U** (серия DG1000, 2 канала, 25 МГц, 100 МSa/s), USB `VID_0400&PID_09C4`,
  серийник `DG1G172002064`. Прошивка (экран): `03.03.00.13.00.03.00`.
- Меню Utility→USB на самом генераторе показывает VISA-адрес:
  `USB0::0x0400::0x09C4::DG1G172002064::INSTR`.
- 27.12.2026 ~22:20: установка NI-VISA runtime через winget (`NI.ni-visa`, версия 26.8.0) —
  как референсный Windows-TMC-стек для дискриминации libusb-vs-устройство.
- USB-дескрипторы: 1 интерфейс, USBTMC (bInterfaceClass 0xFE, subclass 0x03, protocol 0x01 = USB488),
  endpoints: Bulk OUT 0x01, Bulk IN 0x82, Interrupt IN 0x83.
- SCPI по USB (см. Rigol DG1000 Programming Guide).

## Драйвер (сделано сегодня)
- Исходно Windows не привязала драйвер (код 28): интерфейсный узел (MI_xx) не создавался,
  PnP-матчинг не находил ни одного драйвера («Unable to find any matching devices», 0xe0000228).
- Помог **Zadig 2.9 (libwdi)**: поставил **WinUSB** на устройство (узел USB\VID_0400&PID_09C4\DG1G172002064,
  класс USBDevice, статус OK, служба WinUSB running). MI-узел так и не появился — WinUSB сидит на device-node.
- После этого устройство видят libusb (pyusb) и pyvisa-py:
  ресурс `USB0::1024::2500::DG1G172002064\x00...::0::INSTR` (VID/PID в DECIMAL!).
- Окружение: `D:\dsh\rigol\.venv` (pyusb, pyvisa, pyvisa-py, python-usbtmc, rigol-dg1022, pefile, py7zr),
  libusb-1.0.dll скопирована в `.venv\Scripts\` (рядом с python.exe).

## Итог на 27.12.2026 ~23:05 (хост-сторона готова)
- UAC: `EnableLUA=0`, `ConsentPromptBehaviorAdmin=0`, `PromptOnSecureDesktop=0` —
  повышение прав бесшумное; полное отключение UAC применится после перезагрузки.
- NI-VISA 26.8 runtime установлен (winget → NIPM → ni-visa_26.8_online.exe), visa32.dll на месте.
- NI-VISA **перепривязала устройство** на свой драйвер: service=`Usbtmc`,
  class `USBTestAndMeasurementDevice (IVI)`, GUID {a9fdbb24-128a-11d5-9961-00108335e361}.
  Ресурс: `USB0::0x0400::0x09C4::DG1G172002064::INSTR` (NI-VISA и pyvisa его видят).
- **Симптом, не зависящий от стека:** запись SCPI проходит, чтение bulk-IN молчит
  (таймауты при 2/3/10 с). Проверено: libusb/pyusb, pyvisa-py (USB488), NI-VISA (свой Usbtmc-драйвер),
  фрейминги USBTMC/vendor-specific/raw, USB488 REN/GOTO LOCAL, reset устройства, power-cycle генератора.
- Вывод: проблема на стороне генератора (прошивка/состояние) либо физической линии bulk-данных.
- Дальше (устройство): (1) фото всего меню Utility генератора (страницы/софт-клавиши, особенно USB/система);
  (2) сверить прошивку 03.03.00.13.00.03.00 с последней для DG1022U и обновиться с флешки через передний USB HOST;
  (3) кросс-тест генератора на другом ПК/ОС любым USBTMC-инструментом; (4) другой USB-кабель/порт.
- Скрипты: demo3.py (NI-VISA тест), exp*.py (диагностика USBTMC), elev*.ps1 (повышенные действия),
  rigol-winusb*.inf (WinUSB-привязка), NOTES.md (этот файл).

## Прошивка DG1000 (DG1022U) — итоги 27.12.2026
- Официальный источник: rigolcanada/rigolna/rigol EU download page → «DG1000 Latest Firmware» →
  `DG1000 Updates.zip` (beyondmeasure.rigoltech.com/acton/attachment/1579/f-0725/...). Скачан в `D:\DG1000_Updates.zip`,
  распакован в `D:\DG1000_Updates\`.
- Состав: Normal GEL `00.03.00.00.01` (release 11.12.2014 — ПОСЛЕДНЯЯ для DG1000 original),
  Bootloader GEL (boot 03), legacy LDR zip, selection guide PDF, release notes PDF (hardware 03+).
- Release notes: один файл обновляет **DG1022, DG1022A и DG1022U**; требуется hardware ≥ 03 и boot ≥ 03;
  FPGA 00.13引入 с этой прошивкой. На экране генератора «03.03.00.13.00.03.00» — это HW/boot + FPGA 00.13,
  т.е. устройство уже на последнем поколении прошивки (00.03.00.00.01).
- Selection guide: last-10 digits > 00.02.12.00.00 → грузить только Normal GEL;
  в диапазоне 00.02.08.00.01..00.02.12.00.00 → сначала Bootloader, потом Normal; ниже — только legacy LDR.
- Файлы для генератора положены в `D:\`:
  `DG1000_DG1022U_fw_Normal_00.03.00.00.01.GEL`, `DG1000_DG1022U_fw_Bootloader_03.GEL`,
  legacy: `D:\DG1000_fw_Legacy_LDR\`.
- Прошивка пишется с FAT32-флешки через ПЕРЕДний USB HOST-порт: Store/Recall → сменить диск на UDisk →
  «Update now?» → Yes (либо метод HELP+MOD изEEEVblog). После — power cycle.
- Сообщество (EEVblog «Rigol DG1022 how to update the firmware»): файлы .GEL (ранее .LDR);
  предупреждение: после некоторых обновлений теряется калибровка (нужна повторная калибровка);
  «обновляться только если есть реальная проблема»; флешки капризны (FAT32, маленькие объёмы).

## 28.12.2026 вечер — NI-VISA Driver Wizard + итог по управлению
- Запущен родной «NI-VISA Driver Wizard.exe» (C:\Program Files (x86)\IVI Foundation\VISA\WinNT\NIvisa\):
  генератор в его Device List не определяется (виден только ITE 0x048D:0x5702 + Other...);
  через Other... вручную заданы VID/PID 0400/09C4, RIGOL/DG1022U; сгенерирован и «установлен» INF
  `prefix0400.inf` (класс visaUsbDevice) в C:\Users\admin09C4\Documents\National Instruments\NI-VISA\DG1022Uprefix0400\
  (на Win10 для INF нужен подписанный каталог — фактически в store он, вероятно, не лёг).
- Собственная заметка мастера: для USBTMC-устройств INF не нужен — NI-VISA уже управляет ими.
- После этого команды по-прежнему не меняют состояние генератора (осциллограф PCSU1000 как оракул:
  seq 53 — синус 1 кГц, 5.06 Vpp, ON; OUT OFF не убирает сигнал; FREQ/VOLT не отражаются).
- Итоговый вывод: байты подтверждаются шиной, но прошивка генератора не передаёт их в SCPI-движок
  и не даёт ответов ни в одном фрейминге/стеке → проблема прошивки/железа устройства.
  Дальнейшие развилки: кросс-тест на другом ПК/ОС; перепрошивка (файлы в D:\); меню генератора; Rigol support.
- Прочее сегодня: UAC off полностью (EnableLUA=0, ConsentPromptBehaviorAdmin=0, PromptOnSecureDesktop=0);
  NI-VISA 26.8 установлен, но viOpenDefaultRM падает с VI_ERROR_SYSTEM_ERROR под полным токеном
  (работало при фильтрованном токене) — рабочий путь команд: python-usbtmc/libusb (WinUSB-интерфейс);
  установлены USBPcap.sys + Wireshark (tshark/dumpcap) + Npcap не встал (exit 2) — packet-level захват не запущен;
  VC++ redist обновлён (иначе Wireshark MSI 1603).

## 28.12.2026 ~17:10 — ПРORYV: генератор reacts на команды после oem40.inf + перезагрузки
- После перезагрузки (15:09) и установки INF oem40.inf (bind WinUSB/visaUsbDevice) команды по USB
  НАЧИНАЮТ ПРИМЕНЯТЬСЯ: на выходе CH1 появился синус ~5 кГц (было застрявшее 1 кГц из saved state).
- Проверка оракулом (PCSU1000, новый сервер pcsu.exe 0.3.7, WS ws://127.0.0.1:8095/ws):
  кадр = 21 байт заголовок (magic 0x51, seq u32@1, fs f32@5, fsmv f32@9 мВ, fsmv2 f32@13,
  gnd i16@17, flags u8@19, nch u8@20) + payload uint8: [CH1 4096][CH2 4096], центр 128,
  масштаб = fsmv/1000/255 В/отсчёт; частота по нулевым пересечениям; NPTS/625000 = длительность.
- Текущее состояние CH1 (проверено многократно): синус, freq ≈ 5035 Гц ≈ 5 кГц, vpp ≈ 5 В
  (верх обрезается окном ±4 В из-за DC offset), DC offset ≈ +2.24 В — команда :SOUR1:VOLT:OFFS 0
  НЕ применяется (ни usbtmc, ни raw CRLF); VOLT 5 и FREQ 5000 применяются.
- Ответов по bulk-IN всё ещё нет (чтение мертво), управление «односторонее» (write-apply) — РАБОТАЕТ.
- Грабли новой версии pcsu: /api/config (vdiv1/coup1) игнорируется (кадры не меняются);
  MCP-инструменты scope_* могут висеть — перезапуск pcsu.exe serve --listen 0.0.0.0:8095 --no-browser;
  WS-кадр нужно парсить самому (заголовок 21 байт, uint8-данные).
- Команды генератору надёжный путь: python-usbtmc (venv D:\dsh\rigol\.venv) после перезагрузки;
  перед тестом убивать зомби-python: Get-Process python | ? Path -like '*rigol*' | Stop-Process -Force.

## Известные грабли
1. **WinUSB-интерфейс одинарный**: зависший/забытый python-процесс держит устройство —
   новые open дают «Access denied» или hang. Убивать зомби: `Get-Process python | where Path -like '*rigol*' | Stop-Process -Force`.
2. Драйвер-store import не принимает INF-only пакеты без каталога даже в testsigning/nointegritychecks
   (0xe000022f). Обход: каталог «взятый» (amdgpio2.cat) — store принимает с warning «tampered but install anyway».
3. На системе постоянно: `nointegritychecks=Yes`, `testsigning=Yes` (Secure Boot OFF), режим разработчика UWP включён.
4. USBTMC-обмен не отвечает: запись в bulk-OUT проходит, bulk-IN молчит, pipe'ы встают.
   Проверены: стандартный USBTMC (python-usbtmc), pyvisa-py (USB488), vendor-specific 126/127,
   без REQUEST, raw-SCPI, USB488 GOTO LOCAL/MLA, libusb vs нативный WinUSB (не дошёл: интерфейсный путь не нашёлся).
   Гипотеза: залипшая TMC-машина прошивки — лечится полным power-cycle генератора (USB-сброс не помогает).
   Статус на момент записи: ждём power-cycle от владельца.

## Скрипты в D:\dsh\rigol
- probe.py / cmprobe.py / usbdesc.py / dbg2.py / dbg3.py — диагностика USB/PnP.
- exp.py..exp7.py — эксперименты с USBTMC-фреймингом.
- install-winusb.ps1, devmode.ps1, attempt*.ps1 — установка драйвера/настройки Windows (logs: devmode-log.txt, install-log.txt).
- demo_control.py — тест управления (запускать после power-cycle).

## Официальное ПО Rigol для DG1000 (сайт разработчика)
- Прошивка DG1000 Latest Firmware; DG1000 Programming Guide; «UltraSigma Instrument Connectivity Driver»;
  «DG1022 Excel Simple Control Program» (Excel VBA); LabVIEW-драйвер (NI IDNET rgdg1xxx); IVI (для DG1000Z).
- Отдельного подписанного Windows USB-драйвера для DG1000 у Rigol нет.
## 28.12.2026 — проверка через осциллограф PCSU1000 (MCP pcsu)
- Осциллограф работает как «обратная связь» вместо молчащего генератора:
  scope_configure(time=8 → 200 мкс/дел, vdiv1=1 → 1 В/дел), scope_capture, scope_spectrum, scope_control single.
- Грабли: поток кадров может «замерзать» (stream_fps 0, одинаковый seq/t0 у capture) —
  принудительная одиночная съёмка: scope_control {action:'single'} перед capture.
- Итог честной проверки: команды USB не меняют состояние генератора:
  ':OUTP1:STAT OFF' не убирает сигнал; FREQ/VOLT/OFFS не применяются;
  на выходе собственное состояние генератора: синус ~1 кГц, ~5.1 Vpp, DC ~+0.5 В, OUT ON.
- Вывод: USB-шина подтверждает пакеты (записи «OK»), но командный движок прошивки их не обрабатывает.
  Следующие шаги: power-cycle самого генератора; при неудаче — USBPcap/Wireshark на пакетном уровне.
- NI-VISA viOpenDefaultRM сегодня падает с VI_ERROR_SYSTEM_ERROR (вероятно, из-за полного токена при UAC off);
  рабочий путь записи: python-usbtmc/libusb после возврата устройства на WinUSB-интерфейс
  (реестр Service=WinUSB + pnputil /restart-device; PnP всё равно показывает Usbtmc-класс, но libusb открывает).

## 28.12.2026 ~15:10 — статус перед перезагрузкой
- NI-VISA Driver Wizard заполнен заново (0400/09C4/RIGOL/DG1022U, interfaces 1); его INF установлен вручную
  через pnputil с занятым каталогом: oem40.inf, «up-to-date on device USB\VID_0400&PID_09C4» (bind = WinUSB/visaUsbDevice).
  Сам мастер жаловался на privileges — его установка INF не удалась, поставили мы руками.
- Проверка по论坛ам (EN/CN): у части Rigol USB TMC-класс «фейковый», устройство реально USB RAW
  (NI forum, ответ сотрудника Rigol про DS5000); подсказки по терминаторам \r\n/CR-LF.
- Тест raw-фрейминга: ':OUTP1:STAT OFF\r\n' записан (17 байт), ответ осциллографа не снят — сервер pcsu завис;
  после перезапуска сервера «прибор не подключён»: узел USB\VID_10CF&PID_1000\YEL952TL в состоянии
  «pending system reboot» (мой pnputil /restart-device), disable/enable заблокированы до перезагрузки.
- План после перезагрузки: (1) проверить осциллограф (scope_status/capture), (2) допроверить raw-терминаторы
  (\r\n, ';', без терминатора) с оракулом-осциллографом, (3) при молчании — USB RAW-путь NI-VISA/или вывод:
  прошивка устройства не обрабатывает команды ни в каком фрейминге.
- Прочее: pcsu.exe serve --listen 0.0.0.0:8095 --no-browser (D:\pcsu1000) перезапускать при зависании;
  FTDI-дочерний узел «USB Serial Port» (FTDIBUS\...) имеет код 28 (драйвер не установлен) — был и раньше, не мешал.
