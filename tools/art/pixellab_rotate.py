import base64, json, os, sys, time, urllib.request
root='/Users/jasonhoang/Desktop/tutien'
key=[l.split('=',1)[1].strip().strip('"') for l in open(root+'/.env') if l.startswith('PIXELLAB_API_KEY=')][0]
src, direction, out = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
def call(method, path, body=None):
    req=urllib.request.Request('https://api.pixellab.ai/v2'+path, method=method,
        data=json.dumps(body).encode() if body else None,
        headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        print('HTTP', e.code, e.read().decode()[:800]); sys.exit(1)
b64=base64.b64encode(open(src,'rb').read()).decode()
job=call('POST','/generate-8-rotations-v3',{'first_frame':{'type':'base64','base64':b64,'format':'png'},
    'first_frame_direction':direction,'no_background':True,
    'description':'chibi young cultivator, brown high ponytail with red tie, black and grey robe armor with red sash, holding a huge dark grey rectangular heavy ruler-sword with glowing red cracks'})
jid=job['background_job_id']; print('job', jid, flush=True)
t0=time.time()
while True:
    time.sleep(4)
    r=call('GET','/background-jobs/'+jid)
    if r['status']!='processing': break
print('status', r['status'], 'after', int(time.time()-t0),'s', 'usage', r.get('usage'))
lr=r.get('last_response') or {}
if r['status']!='completed': print(json.dumps(lr)[:800]); sys.exit(1)
imgs=lr['images']
order=['south','south-east','east','north-east','north','north-west','west','south-west']
start=order.index(direction)
items = imgs.items() if isinstance(imgs, dict) else [(order[(start+i)%8], im) for i,im in enumerate(imgs)]
for name, im in items:
    d=im['base64'].split(',',1)[-1]
    open(f'{out}/{name}.png','wb').write(base64.b64decode(d)); print('saved', name)
