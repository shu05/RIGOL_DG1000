import pyvisa
import warnings

warnings.filterwarnings('ignore')

rm = pyvisa.ResourceManager('@py')
res = rm.list_resources()
print('resources:', res)
if not res:
    raise SystemExit('device not visible')
inst = rm.open_resource(res[0])
inst.timeout = 3000
print('IDN:', inst.query('*IDN?'), flush=True)

# simple demo: sine 1 kHz, 1 Vpp, output on
inst.write('FUNC SIN')
inst.write('FREQ 1000')
inst.write('VOLT 1')
inst.write('OUTP ON')
print('FREQ?:', inst.query('FREQ?'), flush=True)
print('VOLT?:', inst.query('VOLT?'), flush=True)
print('FUNC?:', inst.query('FUNC?'), flush=True)
print('OUTP?:', inst.query('OUTP?'), flush=True)
print('demo done; output left ON', flush=True)