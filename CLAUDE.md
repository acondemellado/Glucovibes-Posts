# Instrucciones para generar piezas de Instagram

Desde el 23/11/2026 las piezas de Instagram de este repo siguen la estrategia de Glucovibes, que vive fuera del repo porque este es público: en el proyecto «Glucovibes - Motor Instagram» de claude.ai (`claude/estrategia_instagram.md`) y en Dropbox `/Glucovibes/marketing/Plan de marketing/00_estrategia/estrategia_instagram.md`. Léela antes de generar o retocar carruseles, textos o stories. No copies su contenido a este repo.

Lo imprescindible:

1. **Parrilla.** Carruseles y reels conviven. Los carruseles salen martes, jueves y sábado a las 19:30; el miércoles es para el reel. Algún sábado puede ocuparlo un reel en cámara: si ya hay uno programado ese día, no pongas carrusel. Los carruseles ya programados conservan su hueco y su estilo; retoca solo el texto cuando haga falta.
2. **Temas.** Además de las newsletters, usa las ideas de carrusel aprobadas en Dropbox `/Glucovibes/marketing/Plan de marketing/01_ideas/`.
3. **Gancho y cierre.** Primera frase corta, con un mito, una cifra o una comparación. Al menos una de cada dos piezas cierra pidiendo que se envíe a alguien. Última diapositiva guardable (resumen o checklist).
4. **Afirmaciones de salud.** Nunca «pierde peso»: sí «gestiona tu peso» y «entiende tu metabolismo». Nada de prometer alivio, tratar insomnio o diabetes, testimonios para vender, rendimiento garantizado ni diagnóstico. Curvas siempre anónimas y con «la respuesta varía entre personas».
5. **Oferta.** Solo 1 de cada 4 piezas lleva oferta, con los enlaces de la estrategia.
6. **Tono.** Humano y sencillo, como lo diría Beto.
7. **Aprobación.** Nada se programa sin el OK de Beto por email.

Los reels terminados se suben a `reels/<id>/` en este repo para que Buffer pueda leerlos.

**Stories.** Desde el 18/12/2026 las genera y publica el Motor (tarea en la nube, cada mañana) con `tools/story.py`, la mañana siguiente a cada carrusel o reel publicado: `<carpeta>/story.mp4` o `reels/<id>/story.mp4`. No las publiques desde aquí salvo que Beto lo pida; si cambias el formato, cambia `tools/story.py`.
