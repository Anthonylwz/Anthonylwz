"""Genera los SVG del perfil (cabecera, filas de proyecto, vistas previas y stack).

Uso: python scripts/build_profile.py
"""
from __future__ import annotations

import base64
import math
from pathlib import Path
import re

from flipdot import NAME, THEMES, blank, document, flip_board, small_text, stamp
from profile_typography import lettering

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
WIDTH = 840


def save(name, content):
    path = ASSETS / name
    path.write_text(content, encoding='utf-8', newline='\n')
    print(f'{path.relative_to(ROOT).as_posix():42} {path.stat().st_size / 1024:7.1f} KB')


# --- Cabecera ---------------------------------------------------------------

COLS, ROWS, PITCH = 120, 40, 7


def woven(shift=0):
    """Rombos escalonados: el dibujo que se deshace para formar el nombre."""
    grid = blank(COLS, ROWS)
    for r in range(ROWS):
        for c in range(COLS):
            a = int(abs((c + shift) % 24 - 11.5) // 2)
            b = int(abs(r % 20 - 9.5) // 2)
            grid[r][c] = int((a + b) % 4 == 1)
    return grid


def greca(grid, row, shift):
    """Zigzag escalonado al pie, que avanza con cada mensaje."""
    for c in range(COLS):
        step = abs((c + shift) % 12 // 2 - 3)
        grid[row + step][c] = grid[row + step + 1][c] = 1
    return grid


def name_frame(message, shift):
    grid, col = blank(COLS, ROWS), 5
    for word in ('ANTHONY', 'ALEX'):
        for char in word:
            stamp(grid, NAME[char], col, 3)
            col += len(NAME[char][0]) + 2
        col += 4
    small_text(grid, message, 5, 22)
    return greca(grid, 34, shift)


def header(theme):
    frames = [woven(), name_frame('DESARROLLO WEB', 0), name_frame('FRONTEND Y BACKEND', 4), name_frame('DATOS CON PYTHON', 8)]
    css, board = flip_board(frames, [1.5, 5, 5, 5], PITCH, theme, rest=1)
    return document(WIDTH, ROWS * PITCH, 'Anthony Alex. Desarrollo web, frontend y backend, datos con Python.', css, board)


# --- Proyectos --------------------------------------------------------------

ICON_COLS, ICON_ROWS = 24, 12


def icon(*pieces):
    grid = blank(ICON_COLS, ICON_ROWS)
    for bitmap, col, row in pieces:
        stamp(grid, bitmap, col, row)
    return grid


def globe(phase):
    grid = blank(ICON_COLS, ICON_ROWS)
    for r in range(ICON_ROWS):
        y = r - 5.5
        for c in range(ICON_COLS):
            if 4.7 < math.hypot(c - 11.5, y) <= 5.8:
                grid[r][c] = 1
        for lon in (phase - 90, phase - 30, phase + 30):
            half = math.sqrt(max(0, 5.2 ** 2 - y * y))
            if abs(y) < 5:
                grid[r][int(round(11.5 + half * math.sin(math.radians(lon))))] = 1
    plane = 1 + phase // 15 * 2
    for c, r in ((plane, 2), (plane + 1, 2), (plane + 15, 9), (plane + 16, 9)):
        if c < ICON_COLS and math.hypot(c - 11.5, r - 5.5) > 6.4:
            grid[r][c] = 1
    return grid


SCREEN = ['################'] + ['#..............#'] * 7 + ['################', '......####......', '....########....']
PAW = ['...##..##...', '...##..##...', '##........##', '##...##...##', '....####....', '...######...', '..########..', '..###..###..']
FLAMES = [
    ['......#.....', '.....##.....', '.....###....', '....####....', '..#.#####...', '..########..', '.####.#####.', '.###...####.', '.###....###.', '..###..###..', '...######...'],
    ['.....#......', '.....##.....', '....###.....', '....####.#..', '...######...', '..########..', '.#####.####.', '.####...###.', '.###....###.', '..###..###..', '...######...'],
    ['............', '......##....', '.....###....', '.#..####....', '..#######...', '..########..', '.####..####.', '.###...####.', '.###....###.', '..###..###..', '...######...'],
]


LOGO = ['#.....#', '##...##', '#.#.#.#', '#..#..#', '#.....#']


def shop(columns, underline=False):
    """La M de puntos de la tienda se dibuja en la pantalla, de izquierda a derecha."""
    logo = [line[:columns] for line in LOGO]
    return icon((SCREEN, 4, 0), (logo, 8, 1), (['#######'] if underline else [], 8, 7))


def house(floors):
    """La casa se levanta desde la calle: cada piso son dos filas y una losa."""
    levels = [['#..##..##..#', '#..##..##..#']] * 3 + [['#.######...#', '#.######.#.#']]
    lines = [line for level in levels for line in ['############'] + level]
    return icon((lines[-3 * floors:], 6, ICON_ROWS - 3 * floors))


PROJECTS = {
    'peru': ('PeruMeetsWorld', 'React', [globe(p) for p in (0, 15, 30, 45)]),
    'matrix': ('Matrix', 'JavaScript', [shop(4), shop(7), shop(7, True), shop(0)]),
    'veterinaria': ('Veterinaria Pariona', 'JavaScript', [icon((PAW, 0, 4)), icon((PAW, 0, 4), (PAW, 12, 0)), icon((PAW, 12, 0)), icon()]),
    'polleria': ('La Chacra', 'JavaScript', [icon((flame, 6, 0)) for flame in FLAMES]),
    'casa': ('Nuestra casa', 'Three.js', [house(n) for n in (3, 4, 1, 2)]),
}


def project_row(key, theme):
    title, tag, frames = PROJECTS[key]
    colors = THEMES[theme]
    css, board = flip_board(frames, [.95] * len(frames), PITCH, theme, flip=.3, wave=.012, rest=1)
    name, _ = lettering(title, 196, 55, 36, colors['on'], 600, -.2)
    label, _ = lettering(tag, WIDTH - 4, 53, 21, colors['mid'], 400, .2, 'end')
    return document(WIDTH, ICON_ROWS * PITCH, title, css, board + name + label)


def preview(key):
    """Tres pantallas reales del proyecto que avanzan como un desplazamiento vertical."""
    height, hold, move = 472, 3, .7
    title = PROJECTS[key][0]
    shots = [base64.b64encode((ASSETS / 'capturas' / f'{key}-{n}.webp').read_bytes()).decode() for n in (1, 2, 3)]
    step, total = hold + move, 3 * (hold + move)
    frames = ''.join(f'{(i * step) / total * 100:.2f}%,{(i * step + hold) / total * 100:.2f}%{{transform:translateY({-i * height}px)}}' for i in range(3))
    css = (f'@keyframes s{{{frames}100%{{transform:translateY({-3 * height}px)}}}}.s{{animation:s {total:g}s cubic-bezier(.7,0,.2,1) infinite}}'
           f'@keyframes m{{0%,{hold / total * 100:.2f}%{{opacity:1}}{step / total * 100:.2f}%,{(total - move) / total * 100:.2f}%{{opacity:.3}}100%{{opacity:1}}}}'
           f'.m{{opacity:.3;animation:m {total:g}s ease-in-out infinite}}.m:first-of-type{{opacity:1}}'
           + ''.join(f'.m{i}{{animation-delay:{i * step - total:g}s}}' for i in range(3)))
    images = ''.join(f'<image id="p{i}" y="{i * height}" width="{WIDTH}" height="{height}" preserveAspectRatio="xMidYMid slice" href="data:image/webp;base64,{data}"/>' for i, data in enumerate(shots))
    marks = ''.join(f'<rect class="m m{i}" x="{WIDTH / 2 - 78 + i * 54}" y="{height + 16}" width="48" height="4" rx="2" fill="#808489"/>' for i in range(3))
    body = (f'<defs><clipPath id="c"><rect width="{WIDTH}" height="{height}" rx="10"/></clipPath></defs>'
            f'<g clip-path="url(#c)"><g class="s">{images}<use href="#p0" y="{3 * height}"/></g></g>'
            f'<rect x=".5" y=".5" width="{WIDTH - 1}" height="{height - 1}" rx="10" fill="none" stroke="#808489" stroke-opacity=".45"/><g>{marks}</g>')
    return document(WIDTH, height + 28, f'Vista previa de {title}', css, body)


# --- Botones ----------------------------------------------------------------

BUTTONS = {'sitio': 'Abrir el sitio', 'repo': 'Ver el código', 'html': 'HTML', 'javascript': 'JavaScript', 'css': 'CSS', 'notebooks': 'Notebooks'}


def button(label, theme, solid):
    colors = THEMES[theme]
    ink, fill = (colors['tile'], colors['on']) if solid else (colors['on'], colors['tile'])
    text, length = lettering(label, 16, 26, 17, ink, 600 if solid else 400, .1)
    width = round(16 + length + 34)
    arrow = f'M{width - 26} 26l9-9m-7 0h7v7'
    css = '@keyframes a{0%,70%,100%{transform:none}82%{transform:translate(2.5px,-2.5px)}}.a{animation:a 3.6s cubic-bezier(.4,0,.2,1) infinite}'
    body = (f'<rect x=".5" y=".5" width="{width - 1}" height="39" rx="8" fill="{fill}" stroke="{fill if solid else colors["line"]}"/>{text}'
            f'<path class="a" d="{arrow}" fill="none" stroke="{ink}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')
    return document(width, 40, label, css, body)


# --- Stack ------------------------------------------------------------------

# Cada color de marca pasa a uno de tres papeles: tinta, medio o hueco.
INK, MID, GAP, DROP = 'i', 'm', 'g', None
STACK = [
    ('html5', 'HTML5', 'Frontend', {'#E44D26': INK, '#F16529': INK, '#EBEBEB': GAP, '#fff': GAP}),
    ('css3', 'CSS3', 'Frontend', {'#1572B6': INK, '#33A9DC': INK, '#fff': GAP, '#EBEBEB': GAP}),
    ('javascript', 'JavaScript', 'Frontend', {'#F0DB4F': INK, '#323330': GAP}),
    ('react', 'React', 'Frontend', {'#61DAFB': INK}),
    ('vitejs', 'Vite', 'Frontend', {'url(#a)': INK, 'url(#b)': GAP}),
    ('tailwindcss', 'Tailwind CSS', 'Frontend', {'#38bdf8': INK}),
    ('framermotion', 'Motion', 'Frontend', {}),
    ('php', 'PHP', 'Backend', {'url(#a)': DROP, '#777bb3': INK, '#fff': DROP, None: GAP}),
    ('mysql', 'MySQL', 'Backend', {'#00618A': INK}),
    ('firebase', 'Firebase', 'Backend', {'#ffa000': MID, '#f57c00': INK, '#ffca28': INK, '#fff': DROP, '#a52714': DROP}),
    ('python', 'Python', 'Datos', {'url(#python-original-a)': INK, 'url(#python-original-b)': MID, 'url(#python-original-c)': DROP}),
    ('pandas', 'pandas', 'Datos', {'#130754': INK, '#ffca00': MID, '#e70488': MID}),
    ('jupyter', 'Jupyter', 'Datos', {'#767677': MID, '#f37726': INK, '#989798': MID, '#6f7070': MID}),
    ('git', 'Git', 'Versiones', {'#F34F29': INK}),
    ('github', 'GitHub', 'Versiones', {'#181616': INK}),
]


def mono_icon(name, roles):
    """Vuelve a dibujar el icono original con clases en lugar de colores de marca."""
    source = (ASSETS / 'icons' / f'{name}-original.svg').read_text(encoding='utf-8')
    source = re.sub(r'<defs>.*?</defs>|<(linear|radial)Gradient.*?</\1Gradient>', '', source, flags=re.S)
    group = re.search(r'<g fill="([^"]+)"', source)
    shapes = []
    for tag in re.findall(r'<(?:path|circle|ellipse)\b[^>]*>', source):
        fill = re.search(r'\bfill="([^"]+)"', tag)
        color = fill.group(1) if fill else group.group(1) if group else None
        role = roles.get(color, INK)
        if role is DROP:
            continue
        clean = re.sub(r'\s(?:fill|opacity|fill-opacity)="[^"]*"', '', tag).rstrip('/>').rstrip()
        shapes.append(f'{clean} class="{role}"/>')
    return ''.join(shapes)


def stack(theme):
    colors, slot, glide = THEMES[theme], 1.7, .42
    size, gap, left, top = 80, 8, 404, 4
    total = slot * len(STACK)
    # Recorrido en zigzag: el selector siempre pasa a una casilla vecina.
    cells = [(i // 5, i % 5 if i // 5 % 2 == 0 else 4 - i % 5) for i in range(len(STACK))]
    spots = [(left + col * (size + gap), top + row * (size + gap)) for row, col in cells]

    def at(seconds):
        return f'{seconds / total * 100:.3f}%'

    path = ''.join(f'{at(i * slot)},{at((i + 1) * slot - glide)}{{transform:translate({x}px,{y}px)}}' for i, (x, y) in enumerate(spots))
    path += f'100%{{transform:translate({spots[0][0]}px,{spots[0][1]}px)}}'
    half = glide / 2
    tint = lambda name, normal, active: (f'@keyframes {name}{{0%,{at(slot - glide)}{{fill:{active}}}{at(slot - half)},{at(total - half)}{{fill:{normal}}}100%{{fill:{active}}}}}')
    show = (f'@keyframes w{{0%{{opacity:0;transform:translateY(10px)}}{at(.3)},{at(slot - glide)}{{opacity:1;transform:none}}'
            f'{at(slot - .1)},100%{{opacity:0;transform:translateY(-10px)}}}}')
    css = (f'.i{{fill:{colors["on"]}}}.m{{fill:{colors["mid"]}}}.g{{fill:{colors["tile"]}}}'
           + tint('i', colors['on'], colors['tile']) + tint('g', colors['tile'], colors['on'])
           + f'.i{{animation:i {total:g}s linear infinite}}.g{{animation:g {total:g}s linear infinite}}'
           + f'@keyframes p{{{path}}}.p{{transform:translate({spots[0][0]}px,{spots[0][1]}px);animation:p {total:g}s cubic-bezier(.65,0,.2,1) infinite}}'
           + show + f'.w{{opacity:0;animation:w {total:g}s cubic-bezier(.2,.7,.2,1) infinite both}}'
           + ''.join(f'.d{i} .i,.d{i} .g,.w{i}{{animation-delay:{i * slot - (total if i else 0):g}s}}' for i in range(len(STACK)))
           + f'@media(prefers-reduced-motion:reduce){{.w0{{opacity:1}}.d0 .i{{fill:{colors["tile"]}}}.d0 .g{{fill:{colors["on"]}}}}}')
    tiles, icons, words = '', '', ''
    for i, ((name, label, group, roles), (x, y)) in enumerate(zip(STACK, spots)):
        tiles += f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="12" fill="{colors["tile"]}" stroke="{colors["line"]}"/>'
        icons += f'<svg class="d{i}" x="{x + 16}" y="{y + 16}" width="48" height="48" viewBox="0 0 128 128"><title>{label}</title>{mono_icon(name, roles)}</svg>'
        big, _ = lettering(label, 2, 140, 50, colors['on'], 600, -.6)
        small, _ = lettering(group, 4, 180, 24, colors['mid'], 400, .2)
        words += f'<g class="w w{i}">{big}{small}</g>'
    cursor = f'<rect class="p" width="{size}" height="{size}" rx="12" fill="{colors["on"]}"/>'
    return document(WIDTH, 264, 'Stack: ' + ', '.join(item[1] for item in STACK), css, tiles + cursor + icons + words)


if __name__ == '__main__':
    for theme in THEMES:
        save(f'cabecera-{theme}.svg', header(theme))
        save(f'stack-{theme}.svg', stack(theme))
        for key in PROJECTS:
            save(f'fila-{key}-{theme}.svg', project_row(key, theme))
        for key, label in BUTTONS.items():
            save(f'boton-{key}-{theme}.svg', button(label, theme, key == 'sitio'))
    for key in PROJECTS:
        save(f'vista-{key}.svg', preview(key))
