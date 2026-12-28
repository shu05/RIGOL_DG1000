"""MCP-сервер управления генератором RIGOL DG1022U (серия DG1000) по USB.

Транспорт: stdio. Стек: python-usbtmc поверх WinUSB-привязки (oem40.inf).
Особенности прошивки, выявленные в сессии 28.12.2026:
  * команды применяются с задержкой / при открытии следующей USB-сессии,
    поэтому каждая команда отправляется в своей сессии и дублируется
    повторной сессией (flush);
  * устройство не отвечает на запросы по bulk-IN (read -> timeout),
    поэтому проверка состояния — по панели генератора или внешнему осциллографу;
  * SCPI-синтаксис по DG1000 Programming Guide:
      FUNCtion {SINusoid|SQUare|RAMP|PULSe|NOISe|DC|USER}
      APPLy:SINusoid [<freq>[,<amp>[,<offs>]]], APPLy:SQUare [...]
      FUNCtion:SQUare:DCYCle <percent>, FUNCtion:RAMP:SYMMetry <percent>
      OUTPut[1|2]:STATe ON|OFF
"""
import time

import usbtmc
from mcp.server.fastmcp import FastMCP

VID = 0x0400
PID = 0x09C4

mcp = FastMCP("rigol-gen")

_state = {"last": None, "sent": []}


def _session_write(cmd: str) -> None:
    inst = usbtmc.Instrument(VID, PID)
    inst.timeout = 2
    inst.write(cmd if cmd.endswith("\n") else cmd + "\n")
    try:
        inst.close()
    except Exception:
        pass


def _send(cmd: str) -> list:
    """Отправка одной SCPI-команды: сессия + flush-сессия (повтор)."""
    sent = []
    for _ in range(2):
        _session_write(cmd)
        sent.append(cmd)
        time.sleep(0.35)
    _state["last"] = cmd
    _state["sent"].append(cmd)
    _state["sent"] = _state["sent"][-40:]
    return sent


@mcp.tool()
def rigol_idn() -> dict:
    """Запрос *IDN? (устройство обычно молчит: ожидается TMO)."""
    try:
        inst = usbtmc.Instrument(VID, PID)
        inst.timeout = 3
        inst.write("*IDN?\n")
        try:
            data = inst.read()
        except Exception:
            data = None
        try:
            inst.close()
        except Exception:
            pass
        if data is None:
            return {"ok": True, "response": None, "note": "device silent (expected)"}
        return {"ok": True, "response": data.decode("ascii", "replace")}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}


@mcp.tool()
def rigol_apply(shape: str, freq: float | None = None, volt: float | None = None,
                offs: float | None = None, ch: int = 1) -> dict:
    """Быстрая установка формы+параметров одной командой APPLy.

    shape: 'sin' | 'square' | 'ramp' | 'tri' | 'pulse' | 'noise' | 'dc' | 'user' | 'arb' | 'harm'
    (APPLy:SINusoid/SQUare/RAMP/TRIangle/PULSe/NOISe/DC/USER/ARBitrary/HARMonic).
    freq — Гц, volt — Vpp, offs — V (DC offset). ch: 1 или 2.
    """
    name = {"sin": "SINusoid", "sine": "SINusoid", "square": "SQUare", "sq": "SQUare",
            "ramp": "RAMP", "tri": "TRIangle", "triangle": "TRIangle",
            "pulse": "PULSe", "puls": "PULSe", "noise": "NOISe", "nois": "NOISe",
            "dc": "DC", "user": "USER", "arb": "ARBitrary", "arbitrary": "ARBitrary",
            "harm": "HARMonic", "harmonic": "HARMonic"}.get(shape.lower())
    if name is None:
        return {"ok": False, "error": "shape: sin|square|ramp|tri|pulse|noise|dc|user|arb|harm"}
    suffix = f":CH{ch}" if ch == 2 else ""
    parts = [str(x) for x in (freq, volt, offs) if x is not None]
    cmd = f":APPL:{name}{suffix}" + (("," + ",".join(parts)) if parts else "")
    sent = _send(cmd)
    return {"ok": True, "sent": sent, "cmd": cmd}


@mcp.tool()
def rigol_set(func: str | None = None, freq: float | None = None,
              volt: float | None = None, offs: float | None = None,
              duty: float | None = None, sym: float | None = None,
              ch: int = 1) -> dict:
    """Раздельная установка параметров.

    func: SIN|SQU|RAMP|PULS|NOIS|DC|USER (или полные имена из гайда);
    duty — скважность меандра (%), sym — симметрия ramp (%).
    ch: 1 или 2 (в SCPI DG1000 канал задаётся суффиксом :CH2 для некоторых команд
    или префиксом SOUR1/SOUR2 — используются SOUR1/SOUR2).
    """
    src = f":SOUR{ch}"
    sent = []
    if func:
        sent += _send(f"{src}:FUNC {func}")
    if freq is not None:
        sent += _send(f"{src}:FREQ {freq}")
    if volt is not None:
        sent += _send(f"{src}:VOLT {volt}")
    if offs is not None:
        sent += _send(f"{src}:VOLT:OFFS {offs}")
    if duty is not None:
        sent += _send(f"{src}:FUNC:SQUare:DCYCle {duty}")
    if sym is not None:
        sent += _send(f"{src}:FUNC:RAMP:SYMMetry {sym}")
    return {"ok": True, "sent": sent}


@mcp.tool()
def rigol_outp(on: bool, ch: int = 1) -> dict:
    """Включение/выключение выхода канала (OUTP1/OUTP2 STATe)."""
    cmd = f":OUTP{ch}:STAT {'ON' if on else 'OFF'}"
    sent = _send(cmd)
    return {"ok": True, "sent": sent}


@mcp.tool()
def rigol_query(cmd: str, timeout: float = 3.0) -> dict:
    """Отправка произвольного запроса и попытка чтения ответа (ожидаем TMO)."""
    try:
        inst = usbtmc.Instrument(VID, PID)
        inst.timeout = timeout
        inst.write(cmd if cmd.endswith("\n") else cmd + "\n")
        try:
            data = inst.read()
        except Exception:
            data = None
        try:
            inst.close()
        except Exception:
            pass
        if data is None:
            return {"ok": True, "cmd": cmd, "response": None, "note": "TMO (device silent)"}
        return {"ok": True, "cmd": cmd, "response": data.decode("ascii", "replace")}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}


@mcp.tool()
def rigol_state() -> dict:
    """Последние отправленные команды (кэш состояния сервера)."""
    return {"ok": True, "state": _state}


if __name__ == "__main__":
    mcp.run(transport="stdio")