#!/usr/bin/env python3
"""Story de Instagram (1080x1920, 10,8 s) para anunciar una pieza ya publicada.

Mismo formato que las stories hechas a mano desde el chat de carruseles:
  0-3,6 s   logo + «NUEVO POST» (o «NUEVO REEL») + tarjeta con la portada
  3,6-7,2 s la misma cabecera + tarjeta con la diapositiva de la curva
  7,2-10,8 s cierre: logo + «YA EN EL PERFIL» + título + «Toca nuestro perfil…»
Música: tools/story_assets/musica_pulso.m4a.

Uso:
  Carrusel (lee post.json y las diapositivas de la carpeta):
    python3 tools/story.py --carpeta 27_fibra-25-gramos
  Reel (portada y fotograma de la curva sacados del vídeo):
    python3 tools/story.py --reel reels/R-261216-1 --titulo "¿Tortitas de arroz?" --titulo-rojo "Mira la curva."
  Opciones: --out (por defecto <carpeta>/story.mp4), --card2 <png> (forzar la 2.ª tarjeta),
            --segundo-curva <s> (reel: segundo del fotograma de la curva; por defecto 45 % del vídeo).
"""
import argparse, json, re, subprocess, sys, tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ASSETS = Path(__file__).resolve().parent / "story_assets"
FONDO, ROJO, NEGRO, GRIS = "#FBF7F1", "#F3433C", "#141414", "#3A3834"
DUR = 10.8


def css():
    f = "".join(
        f"@font-face{{font-family:N;font-weight:{w};src:url('file://{ASSETS}/nunito-latin-{w}-normal.woff2')}}"
        for w in (700, 800, 900))
    return f + f"""
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:1080px;height:1920px;background:{FONDO};font-family:N,'Noto Color Emoji',sans-serif;overflow:hidden}}
.logo{{width:265px;display:block;margin:0 auto}}
.pill{{display:inline-block;background:{ROJO};color:#fff;font-weight:900;letter-spacing:4px;
      font-size:38px;padding:14px 36px;border-radius:60px}}
.cab{{position:absolute;top:275px;left:0;right:0;text-align:center}}
.cab .pill{{margin-top:48px}}
.card{{position:absolute;top:532px;left:50%;transform:translateX(-50%);height:1021px;border-radius:38px;
      overflow:hidden;box-shadow:0 30px 70px rgba(60,40,20,.13),0 6px 18px rgba(60,40,20,.08)}}
.card img{{height:100%;display:block}}
.fin{{position:absolute;top:0;bottom:0;left:60px;right:60px;display:flex;flex-direction:column;
     align-items:center;justify-content:center;text-align:center;padding-bottom:40px}}
.fin .pill{{margin:46px 0 60px}}
.fin h1{{font-weight:900;font-size:86px;line-height:1.05;color:{NEGRO};letter-spacing:-1px}}
.fin h1 span{{color:{ROJO}}}
.fin p{{font-weight:800;font-size:40px;color:{GRIS};margin-top:22px;line-height:1.4}}
"""


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def html_tarjeta(img, etiqueta):
    return (f"<html><head><style>{css()}</style></head><body><div class='cab'>"
            f"<img class='logo' src='file://{ASSETS}/logo.png'><br><span class='pill'>{etiqueta}</span></div>"
            f"<div class='card'><img src='file://{img}'></div></body></html>")


def html_cierre(titulo, rojo, accion):
    return (f"<html><head><style>{css()}</style></head><body><div class='fin'>"
            f"<img class='logo' src='file://{ASSETS}/logo.png'><span class='pill'>YA EN EL PERFIL</span>"
            f"<h1>{esc(titulo)}<br><span>{esc(rojo)}</span></h1>"
            f"<p>{accion}<br>glucovibes.com</p></div></body></html>")


def render(htmls, tmp):
    from playwright.sync_api import sync_playwright
    out = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        for i, h in enumerate(htmls):
            f = tmp / f"f{i}.html"; f.write_text(h, encoding="utf-8")
            pg.goto(f"file://{f}"); pg.wait_for_timeout(400)
            png = tmp / f"f{i}.png"; pg.screenshot(path=str(png)); out.append(png)
        b.close()
    return out


def video(frames, out):
    a, b, c = frames
    fc = ("[0:v]fps=30,format=yuv420p,fade=t=in:st=0:d=0.3:color=0xFBF7F1[a];"
          "[1:v]fps=30,format=yuv420p[b];[2:v]fps=30,format=yuv420p[c];"
          "[a][b]xfade=transition=fade:duration=0.4:offset=3.4[ab];"
          "[ab][c]xfade=transition=fade:duration=0.4:offset=7.0,fade=t=out:st=10.4:d=0.4[v];"
          f"[3:a]atrim=0:{DUR},afade=t=out:st=10.0:d=0.8[au]")
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-loop", "1", "-t", "3.8", "-i", str(a),
           "-loop", "1", "-t", "4.0", "-i", str(b),
           "-loop", "1", "-t", "3.8", "-i", str(c),
           "-i", str(ASSETS / "musica_pulso.m4a"),
           "-filter_complex", fc, "-map", "[v]", "-map", "[au]",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-t", str(DUR), "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)


def frame_reel(mp4, seg, dst):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(seg), "-i", str(mp4), "-frames:v", "1", str(dst)], check=True)
    return dst


def duracion(mp4):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--carpeta"); g.add_argument("--reel")
    ap.add_argument("--titulo"); ap.add_argument("--titulo-rojo")
    ap.add_argument("--card2"); ap.add_argument("--segundo-curva", type=float)
    ap.add_argument("--out")
    a = ap.parse_args()
    tmp = Path(tempfile.mkdtemp(prefix="story_"))

    if a.carpeta:
        d = (RAIZ / a.carpeta).resolve()
        post = json.loads((d / "post.json").read_text(encoding="utf-8"))
        slides = post.get("slides", [])
        s0 = slides[0] if slides else {}
        titulo = a.titulo or s0.get("titulo", "")
        rojo = a.titulo_rojo or s0.get("titulo_rojo", "")
        n2 = next((i + 1 for i, s in enumerate(slides) if s.get("tipo") == "imagen"), 2 if len(slides) > 1 else 1)
        card1 = d / "slide_01.png"
        card2 = Path(a.card2).resolve() if a.card2 else d / f"slide_{n2:02d}.png"
        etiqueta, accion = "NUEVO POST", "Toca nuestro perfil y desliza el carrusel 👆"
        out = Path(a.out) if a.out else d / "story.mp4"
    else:
        d = (RAIZ / a.reel).resolve()
        mp4 = d / "reel.mp4"
        if not (a.titulo and a.titulo_rojo):
            sys.exit("Para un reel hacen falta --titulo y --titulo-rojo")
        titulo, rojo = a.titulo, a.titulo_rojo
        card1 = frame_reel(mp4, 0.5, tmp / "r1.png")
        seg = a.segundo_curva if a.segundo_curva is not None else round(duracion(mp4) * 0.45, 2)
        card2 = Path(a.card2).resolve() if a.card2 else frame_reel(mp4, seg, tmp / "r2.png")
        etiqueta, accion = "NUEVO REEL", "Toca nuestro perfil y mira el reel 👆"
        out = Path(a.out) if a.out else d / "story.mp4"

    for c in (card1, card2):
        if not Path(c).exists():
            sys.exit(f"No existe {c}")
    frames = render([html_tarjeta(card1, etiqueta), html_tarjeta(card2, etiqueta),
                     html_cierre(titulo, rojo, accion)], tmp)
    video(frames, out)
    print(out)


if __name__ == "__main__":
    main()
