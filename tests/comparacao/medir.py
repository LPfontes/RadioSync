# Medições da comparação com o monolito (docs/trade-off-monolito.md).
# Uso, dentro da rede do Compose, com um musica4min.mp3 na pasta montada em /w:
#   python medir.py <lote|kill|replicas> <url-base> <url-de-upload>
# No modo "kill", mate o processo que converte ~1 s depois de "KILL resposta"
# (versão nova) ou de "INICIO" (monolito) e religue-o em seguida.
import json,sys,time,urllib.request,concurrent.futures as cf
modo,base,up=sys.argv[1:4]
def req(url,data=None,h={},t=120):
    r=urllib.request.urlopen(urllib.request.Request(url,data=data,headers=h),timeout=t); return r.status,r.read()
def estacao():
    d=json.loads(req(base+'/api/v1/stations',b'{}',{'Content-Type':'application/json'})[1]); return d['stationId'],d['djToken']
audio=open('/w/musica4min.mp3','rb').read()
def enviar(s,tk):
    b=b'--X\r\nContent-Disposition: form-data; name="file"; filename="m.mp3"\r\nContent-Type: audio/mpeg\r\n\r\n'+audio+b'\r\n--X--\r\n'
    t=time.monotonic()
    try: c=req(up+f'/api/v1/stations/{s}/upload',b,{'Authorization':'Bearer '+tk,'Content-Type':'multipart/form-data; boundary=X'})[0]
    except Exception as e: c=type(e).__name__
    return c,time.monotonic()-t
def faixas(s,tk):
    try: return len(json.loads(req(base+f'/api/v1/stations/{s}/repository',None,{'Authorization':'Bearer '+tk},5)[1]) or [])
    except Exception as e: return 'erro:'+type(e).__name__
def esperar(s,tk,n,limite):
    t=time.monotonic()
    while time.monotonic()-t<limite:
        q=faixas(s,tk)
        if q==n: return True
        time.sleep(0.5)
    return False
if modo=='lote':
    s,tk=estacao(); t=time.monotonic()
    with cf.ThreadPoolExecutor(20) as ex: r=list(ex.map(lambda _:enviar(s,tk),range(20)))
    resp=time.monotonic()-t; ok=esperar(s,tk,20,300)
    print(f'LOTE codigos={set(c for c,_ in r)} ultima_resposta={resp:.1f}s 20_prontas={ok} em={time.monotonic()-t:.1f}s')
elif modo=='kill':
    s,tk=estacao(); t=time.monotonic(); print('INICIO',flush=True)
    c,d=enviar(s,tk); print(f'KILL resposta={c} em={d:.2f}s',flush=True)
    ok=esperar(s,tk,1,90); print(f'KILL faixa_disponivel={ok} em={time.monotonic()-t:.1f}s estacao_responde={faixas(s,tk)}')
elif modo=='replicas':  # base = réplica A, up = réplica B
    s,tk=estacao()
    try: print('REPLICAS consulta na B:',req(up+f'/api/v1/stations/{s}')[0])
    except Exception as e: print('REPLICAS consulta na B:',e)
