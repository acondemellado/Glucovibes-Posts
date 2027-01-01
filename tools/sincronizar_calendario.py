"""Pone el calendario al día con lo que hay de verdad en Buffer.

Uso: python3 tools/sincronizar_calendario.py <list_posts.json> [más.json] [--hoy AAAA-MM-DD]

Los ficheros son la respuesta de `list_posts` de Buffer (canal de Instagram): los publicados (sent)
y los que no lo están (draft, needs_approval, scheduled, error). Buffer manda:
  sent -> publicado · scheduled -> programado · draft -> nunca «programado» (pasa a «aprobado»)
Actualiza calendario.json, CALENDARIO.md y el `estado`/`fecha_sugerida` de cada post.json.
No toca Buffer. Lo que no sabe resolver lo lista como AVISO y no lo cambia.
"""
import datetime as dt, json, os, re, sys
from zoneinfo import ZoneInfo

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
TZ = ZoneInfo('Europe/Madrid')
DIAS = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo']
FIJOS = ('publicado', 'descartado')


def leer_buffer(rutas):
    posts = {}
    for r in rutas:
        d = json.load(open(r, encoding='utf-8'))
        if isinstance(d, list) and d and 'text' in d[0]:
            d = json.loads(d[0]['text'])
        for n in (e['node'] for e in d['edges']):
            src = ((n.get('assets') or [{}])[0].get('source') or '')
            m = re.search(r'/Glucovibes-Posts/[^/]+/(.+)/([^/]+)$', src, re.I)
            if n.get('channelService') != 'instagram' or (m and m.group(2) == 'story.mp4'):
                continue
            posts[n['id']] = {'status': n['status'], 'dueAt': n.get('dueAt'), 'carpeta': m and m.group(1)}
    return posts


def local(iso):
    return dt.datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone(TZ)


def corta(f):
    return f'{f[8:10]}/{f[5:7]}'


def main():
    args = sys.argv[1:]
    hoy = dt.datetime.now(TZ).date().isoformat()
    if '--hoy' in args:
        i = args.index('--hoy'); hoy = args[i + 1]; del args[i:i + 2]
    if not args:
        sys.exit(__doc__)
    buf = leer_buffer(args)
    ruta = os.path.join(ROOT, 'calendario.json')
    cal = json.load(open(ruta, encoding='utf-8'))
    pubs = cal['publicaciones']
    cambios, avisos, vistos = [], [], set()

    for p in pubs:
        carpeta = p.get('carpeta')
        pj = os.path.join(ROOT, carpeta, 'post.json') if carpeta else None
        raw = open(pj, encoding='utf-8').read() if pj and os.path.exists(pj) else None
        pid = p.get('buffer_id') or (raw and (json.loads(raw).get('buffer') or {}).get('instagram_post_id'))
        b = buf.get(pid)
        antes = (p['estado'], p['fecha'], p['hora'])
        if b:
            vistos.add(pid)
            st = b['status']
            if st in ('sent', 'scheduled'):
                f = local(b['dueAt'])
                nueva = f.date().isoformat()
                if nueva != p['fecha']:
                    p['nota'] = (p.get('nota', '') + f" Prevista el {corta(p['fecha'])}; "
                                 + ('publicada' if st == 'sent' else 'programada') + f' el {corta(nueva)}.').strip()
                p.update(fecha=nueva, dia=DIAS[f.weekday()],
                         hora=p['hora'] if st == 'sent' and nueva == p['fecha'] else f.strftime('%H:%M'),
                         estado='publicado' if st == 'sent' else 'programado')
            elif st == 'error':
                avisos.append(f"{p['fecha']} {carpeta}: Buffer da error al publicar")
            elif p['estado'] in ('programado', 'publicado'):
                p['estado'] = 'aprobado'
            for k in [k for k in p if k.startswith('nota_buffer')]:
                del p[k]
            if st in ('draft', 'needs_approval'):
                p['nota_buffer'] = f"En borrador en Buffer{' con su fecha' if b['dueAt'] else ', sin fecha'}; no está programada (comprobado el {hoy})."
        elif pid and p['estado'] not in FIJOS:
            avisos.append(f"{p['fecha']} {carpeta}: su post {pid} no aparece en Buffer")
        if p['estado'] in ('pendiente', 'revisar', 'aprobado', 'programado') and p['fecha'] < hoy:
            avisos.append(f"{p['fecha']} {carpeta or p['tema']}: fecha pasada y sigue en «{p['estado']}»")
        ahora = (p['estado'], p['fecha'], p['hora'])
        if ahora != antes:
            cambios.append(f"{carpeta}: {' '.join(antes)} -> {' '.join(ahora)}")
        # post.json: solo la pieza original, no las repeticiones ni los reels
        if raw and not p.get('buffer_id'):
            nuevo = re.sub(r'("estado":\s*")[^"]*', lambda m: m[1] + p['estado'], raw, count=1)
            if b and b['status'] in ('sent', 'scheduled'):
                fs = f"{p['fecha']} ({p['dia']}) {p['hora']}"
                nuevo = re.sub(r'("fecha_sugerida":\s*")[^"]*', lambda m: m[1] + fs, nuevo, count=1)
            if nuevo != raw:
                json.loads(nuevo)
                open(pj, 'w', encoding='utf-8').write(nuevo)
                cambios.append(f'{carpeta}/post.json')

    for pid, b in buf.items():
        if pid not in vistos and b['status'] in ('sent', 'scheduled') and b['carpeta']:
            avisos.append(f"{local(b['dueAt']).date()} {b['carpeta']}: está en Buffer ({b['status']}, {pid}) y no en el calendario")

    pubs.sort(key=lambda p: (p['fecha'], p['hora']))
    dias = {}
    for p in pubs:
        if p['fecha'] >= hoy and p['estado'] != 'descartado':
            dias.setdefault(p['fecha'], []).append(p['tema'])
    avisos += [f'{f}: coinciden {len(t)} piezas: ' + ' / '.join(t) for f, t in dias.items() if len(t) > 1]
    if cambios or cal != json.load(open(ruta, encoding='utf-8')):
        cal['actualizado'] = hoy
        open(ruta, 'w', encoding='utf-8').write(json.dumps(cal, ensure_ascii=False, indent=2) + '\n')
    md = os.path.join(ROOT, 'CALENDARIO.md')
    cab = open(md, encoding='utf-8').read().split('| Fecha |')[0]
    filas = ''.join(f"| {p['fecha']} | {p['dia']} | {p.get('pilar') or p.get('formato', '')} | {p['tema']} | {p['estado']} |\n" for p in pubs)
    open(md, 'w', encoding='utf-8').write(cab + '| Fecha | Día | Pilar | Tema | Estado |\n|---|---|---|---|---|\n' + filas)
    print(f'{len(cambios)} cambios'); print('\n'.join(cambios))
    print(f'{len(avisos)} avisos'); print('\n'.join('AVISO ' + a for a in avisos))


if __name__ == '__main__':
    main()
