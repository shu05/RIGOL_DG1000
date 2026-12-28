import usb.core
import usb.util
import struct
import time

cmds = [b':OUTP1:STAT OFF\n', b':SOUR1:FUNC SIN\n', b':SOUR1:FREQ 5000\n',
        b':SOUR1:VOLT 5\n', b':SOUR1:VOLT:OFFS 0\n', b':OUTP1:STAT ON\n']

for k, cmd in enumerate(cmds):
    d = None
    try:
        d = usb.core.find(idVendor=0x0400, idProduct=0x09C4)
        if d is None:
            print(k, 'device not found', flush=True)
            continue
        try:
            d.reset()
        except Exception as e:
            print(k, 'reset err', type(e).__name__, flush=True)
        time.sleep(0.8)
        d = usb.core.find(idVendor=0x0400, idProduct=0x09C4)
        d.set_configuration()
        cfg = d.get_active_configuration()
        iface = cfg[(0, 0)]
        usb.util.claim_interface(d, iface)
        ep_out = None
        for ep in iface:
            if usb.util.endpoint_direction(ep.bEndpointAddress) == usb.util.ENDPOINT_OUT:
                ep_out = ep
        payload = struct.pack('<LBxxx', len(cmd), 1) + cmd
        data = struct.pack('BBBx', 1, 1, ~1 & 0xFF) + payload
        n = d.write(ep_out.bEndpointAddress, data, timeout=2000)
        print(f'session {k}: {cmd!r} bytes={n}', flush=True)
    except Exception as e:
        print(f'session {k} err: {type(e).__name__} {str(e)[:100]}', flush=True)
    finally:
        try:
            if d is not None:
                usb.util.dispose_resources(d)
        except Exception:
            pass
    time.sleep(0.7)
print('done', flush=True)