import pathlib

path = pathlib.Path(r'C:\Users\danie\Desktop\pipeline_tiktok_ai_kit.md')
md = path.read_text(encoding='utf-8')

new_row = (
    '| `max_words_per_clip` fijo en 23 para todos los estilos '
    '| `comic_novela_grafica` y `stop_motion_plastilina` usan clips de 6s; '
    '23 palabras = 9s de habla \u2192 Veo nunca completaba el audio '
    '| `floor(timing_seconds \u00d7 words_per_second)` por estilo en el cat\u00e1logo; '
    'orquestador y validador leen el valor del estilo elegido: '
    'comic=18, stop_motion=15, pelicula/anime=24, resto=22 |'
)

old_footer = (
    ' |\n---\n---\n\n'
    '*Generado el 2026-12-13 - TikTok AI Kit \u00b7 rama `master` \u00b7 commit `e096dee`*'
)
new_footer = (
    ' |\n' + new_row + '\n---\n---\n\n'
    '*Generado el 2026-12-13 - TikTok AI Kit \u00b7 rama `master` \u00b7 commit `b372b03`*'
)

if old_footer in md:
    md = md.replace(old_footer, new_footer, 1)
    path.write_text(md, encoding='utf-8')
    print('OK')
else:
    idx = md.rfind('e096dee')
    print('NOT FOUND. Near e096dee:')
    print(repr(md[max(0, idx-50):idx+80]))
