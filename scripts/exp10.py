import usb.core
import usb.util
import struct
import time

d = usb.core.find(idVendor=0x0400, idProduct=0x09C4)
d.set_configuration()
cfg = d.get_active_configuration()
iface = cfg[(0, 0)]
usb.util.claim_interface(d, iface)
ep_out = ep_in = ep_int = None
for ep in iface:
    ad = ep.bEndpointAddress
    if usb.util.endpoint_direction(ad) == usb.util.ENDPOINT_IN:
        if usb.util.endpoint_type(ep.bmAttributes) == usb.util.ENDPOINT_TYPE_BULK:
            ep_in = ep
        else:
            ep_int = ep
    else:
        ep_out = ep


def hdr(msgid, btag, extra):
    return struct.pack('BBBx', msgid, btag, ~btag & 0xFF) + extra


def wr(tag, data, t=1000):
    try:
        n = d.write(ep_out.bEndpointAddress, data, timeout=t)
        print(tag, 'write ok', n, flush=True)
        return True
    except Exception as e:
        print(tag, 'write err:', type(e).__name__, e, flush=True)
        return False


def rd(tag, t=2000):
    try:
        r = d.read(ep_in.bEndpointAddress, 300, timeout=t)
        print(tag, 'read:', repr(bytes(r)), flush=True)
        return True
    except Exception as e:
        print(tag, 'read err:', type(e).__name__, e, flush=True)
        return False


msg = b'*IDN?\n'
pad = b'\0' * ((4 - (len(msg) % 4)) % 4)
std_out = hdr(1, 1, struct.pack('<LBxxx', len(msg), 1)) + msg + pad
req_in = hdr(2, 2, struct.pack('<LBBxx', 256, 0, 0))

# USB488 REN control (160) -> remote state
wr('ren', hdr(160, 1, b'\0' * 8))
time.sleep(0.5)
wr('idn', std_out)
time.sleep(0.3)
wr('req', req_in)
rd('resp_after_ren')
# then goto local and retry
wr('goto_local', hdr(161, 3, b'\0' * 8))
time.sleep(0.3)
wr('idn2', hdr(1, 4, struct.pack('<LBxxx', len(msg), 1)) + msg + pad)
time.sleep(0.3)
wr('req2', hdr(2, 5, struct.pack('<LBBxx', 256, 0, 0)))
rd('resp_after_gotolocal')
print('done', flush=True)