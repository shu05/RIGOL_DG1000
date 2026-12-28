import usb.core
import usb.util
import struct
import time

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


def hdr(msgid, btag, extra):
    return struct.pack('BBBx', msgid, btag, ~btag & 0xFF) + extra


def wr(msgid, payload, btag, t=1500):
    data = hdr(msgid, btag, payload)
    n = d.write(ep_out.bEndpointAddress, data, timeout=t)
    print(f'write msgid={msgid} n={n}', flush=True)


def rd(tag, t=1500):
    try:
        r = d.read(ep_in.bEndpointAddress, 300, timeout=t)
        print(tag, 'read:', repr(bytes(r)), flush=True)
    except Exception as e:
        print(tag, 'read err:', type(e).__name__, flush=True)


cmd = b':OUTP1:STAT OFF\n'
pad = b'\0' * ((4 - (len(cmd) % 4)) % 4)
# vendor-specific OUT (126): header + size(4) + data
wr(126, struct.pack('<Lxxxx', len(cmd)) + cmd + pad, 1)
time.sleep(0.8)
rd('after VS OUT')
# vendor-specific IN request (127): header + size
wr(127, struct.pack('<Lxxxx', 256), 2)
time.sleep(0.4)
rd('after VS IN req')
print('done', flush=True)