import usb.core
import usb.util
import struct
import time
import sys

stage = sys.argv[1]

d = usb.core.find(idVendor=0x0400, idProduct=0x09C4)
if d is None:
    print('no device', flush=True)
    raise SystemExit(1)
if stage == 'ren':
    try:
        d.reset()
        print('reset ok', flush=True)
    except Exception as e:
        print('reset err', type(e).__name__, flush=True)
    time.sleep(0.9)
    d = usb.core.find(idVendor=0x0400, idProduct=0x09C4)
d.set_configuration()
cfg = d.get_active_configuration()
iface = cfg[(0, 0)]
usb.util.claim_interface(d, iface)
ep_out = ep_in = None
for ep in iface:
    ad = ep.bEndpointAddress
    if usb.util.endpoint_direction(ad) == usb.util.ENDPOINT_IN:
        if usb.util.endpoint_type(ep.bmAttributes) == usb.util.ENDPOINT_TYPE_BULK:
            ep_in = ep
    else:
        ep_out = ep

if stage == 'ren':
    for ad in (ep_out.bEndpointAddress, ep_in.bEndpointAddress):
        try:
            d.clear_halt(ad)
            print('clear_halt', hex(ad), 'ok', flush=True)
        except Exception as e:
            print('clear_halt', hex(ad), 'err', type(e).__name__, flush=True)
    data = struct.pack('BBBx', 160, 1, ~1 & 0xFF) + b'\0' * 8
    n = d.write(ep_out.bEndpointAddress, data, timeout=1500)
    print('REN sent n=', n, flush=True)
elif stage == 'off':
    cmd = b':OUTP1:STAT OFF\n'
    payload = struct.pack('<LBxxx', len(cmd), 1) + cmd
    data = struct.pack('BBBx', 1, 1, ~1 & 0xFF) + payload
    try:
        n = d.write(ep_out.bEndpointAddress, data, timeout=1500)
        print('OFF sent n=', n, flush=True)
    except Exception as e:
        print('OFF write err:', type(e).__name__, flush=True)
time.sleep(0.8)
usb.util.dispose_resources(d)
print('stage', stage, 'done', flush=True)