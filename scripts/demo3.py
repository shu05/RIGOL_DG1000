import pyvisa

rm = pyvisa.ResourceManager()
print('backend:', rm, flush=True)
res = rm.list_resources()
print('resources:', res, flush=True)

target = None
for r in res:
    if '0400' in r and '09C4' in r:
        target = r
        break
if target is None:
    for r in res:
        if r.startswith('USB'):
            target = r
            break
print('target:', target, flush=True)
if target is None:
    raise SystemExit('device not visible via NI-VISA')

inst = rm.open_resource(target)
inst.timeout = 3000
print('IDN:', inst.query('*IDN?'), flush=True)
inst.write('FUNC SIN')
inst.write('FREQ 1000')
inst.write('VOLT 1')
inst.write('OUTP ON')
print('FREQ?:', inst.query('FREQ?'), flush=True)
print('VOLT?:', inst.query('VOLT?'), flush=True)
print('OUTP?:', inst.query('OUTP?'), flush=True)
print('demo done; output left ON', flush=True)