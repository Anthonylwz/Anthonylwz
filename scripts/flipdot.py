"""Tablero de fichas giratorias en SVG: monocromo, mate y sin JavaScript.

Cada ficha solo tiene dos caras. Las que comparten columna y secuencia de estados
se agrupan en un único trazo, que gira sobre el eje de su columna; así el archivo
pesa poco aunque el tablero tenga miles de fichas.
"""
from __future__ import annotations

THEMES = {
    'dark': {'on': '#e8eaed', 'disc': '#c3c7cc', 'mid': '#8f949c', 'off': '#1f2329', 'line': '#30353c', 'tile': '#161a20'},
    'light': {'on': '#1c1e21', 'disc': '#2b2e33', 'mid': '#686d74', 'off': '#e8eaec', 'line': '#d3d6da', 'tile': '#f3f4f5'},
}

# Letras del nombre: 8 x 14 fichas, trazo doble y esquinas cortadas como Oxanium.
_BAR, _FULL, _CUT = '##....##', '########', '.######.'
NAME = {
    'A': [_CUT, _FULL] + [_BAR] * 4 + [_FULL] * 2 + [_BAR] * 6,
    'N': [_BAR, '###...##', '####..##', '####..##', '##.##.##', '##.##.##', '##..####', '##..####', '##...###'] + [_BAR] * 5,
    'T': [_FULL, _FULL] + ['...##...'] * 12,
    'H': [_BAR] * 6 + [_FULL] * 2 + [_BAR] * 6,
    'O': [_CUT, _FULL] + [_BAR] * 10 + [_FULL, _CUT],
    'Y': [_BAR] * 5 + ['###..###', _CUT, '..####..'] + ['...##...'] * 6,
    'L': ['##.....'] * 12 + ['#######'] * 2,
    'E': ['#######'] * 2 + ['##.....'] * 4 + ['######.'] * 2 + ['##.....'] * 4 + ['#######'] * 2,
    'X': [_BAR] * 3 + ['###..###', '.##..##.', '.######.', '..####..', '..####..', '.######.', '.##..##.', '###..###'] + [_BAR] * 3,
}

# Alfabeto de 5 x 7, una cifra por fila (bit alto = ficha izquierda).
SMALL = {
    'A': (14, 17, 17, 31, 17, 17, 17), 'B': (30, 17, 17, 30, 17, 17, 30), 'C': (14, 17, 16, 16, 16, 17, 14),
    'D': (30, 17, 17, 17, 17, 17, 30), 'E': (31, 16, 16, 30, 16, 16, 31), 'F': (31, 16, 16, 30, 16, 16, 16),
    'H': (17, 17, 17, 31, 17, 17, 17), 'I': (14, 4, 4, 4, 4, 4, 14), 'K': (17, 18, 20, 24, 20, 18, 17),
    'L': (16, 16, 16, 16, 16, 16, 31), 'N': (17, 25, 21, 19, 17, 17, 17), 'O': (14, 17, 17, 17, 17, 17, 14),
    'P': (30, 17, 17, 30, 16, 16, 16), 'R': (30, 17, 17, 30, 20, 18, 17), 'S': (15, 16, 16, 14, 1, 1, 30),
    'T': (31, 4, 4, 4, 4, 4, 4), 'W': (17, 17, 17, 21, 21, 27, 17), 'Y': (17, 17, 10, 4, 4, 4, 4),
    ' ': (0,) * 7,
}


def blank(cols, rows):
    return [[0] * cols for _ in range(rows)]


def stamp(grid, bitmap, col, row):
    """Copia un dibujo ('#' = encendida) sobre el tablero, recortando lo que sobre."""
    for r, line in enumerate(bitmap):
        for c, char in enumerate(line):
            if char == '#' and 0 <= row + r < len(grid) and 0 <= col + c < len(grid[0]):
                grid[row + r][col + c] = 1
    return grid


def small_text(grid, text, col, row):
    for char in text:
        stamp(grid, [f'{bits:05b}'.replace('1', '#').replace('0', '.') for bits in SMALL[char]], col, row)
        col += 6
    return grid


def flip_board(frames, holds, pitch, theme, *, flip=.34, wave=.011, rest=0, x=0, y=0, prefix='f'):
    """Devuelve (css, svg) de un tablero que recorre `frames` en bucle.

    holds: segundos de cada cuadro. wave: retraso por columna. rest: cuadro que se
    muestra si la persona pidió menos movimiento.
    """
    colors = THEMES[theme]
    count, rows, cols = len(frames), len(frames[0]), len(frames[0][0])
    total = sum(holds)
    ends = [sum(holds[:i + 1]) for i in range(count)]
    ends[-1] = total - flip
    groups = {}
    for c in range(cols):
        for r in range(rows):
            state = ''.join(str(frame[r][c]) for frame in frames)
            moving = '0' in state and '1' in state
            groups.setdefault((state, c if moving else None), []).append((c, r))

    def face(bit):
        return colors['disc'] if bit == '1' else colors['off']

    def percent(seconds):
        return f'{seconds / total * 100:.3f}%'

    css, body, used_states, used_cols = [], [], set(), set()
    for (state, column), dots in sorted(groups.items(), key=lambda item: (item[0][1] is not None, item[0][1] or 0, item[0][0])):
        path = ''.join(f'M{x + (c + .5) * pitch:g} {y + (r + .5) * pitch:g}h.01' for c, r in dots)
        if column is None:
            body.append(f'<path stroke="{face(state[0])}" d="{path}"/>')
            continue
        used_states.add(state)
        used_cols.add(column)
        body.append(f'<path class="{prefix}{state} {prefix}c{column}" stroke="{face(state[rest])}" d="{path}"/>')
    for state in sorted(used_states):
        steps = [f'0%{{stroke:{face(state[0])};transform:none}}']
        for k in range(count):
            now, after = state[k], state[(k + 1) % count]
            if now == after:
                continue
            start = ends[k]
            steps.append(f'{percent(start)}{{stroke:{face(now)};transform:none;animation-timing-function:cubic-bezier(.6,0,1,.7)}}')
            steps.append(f'{percent(start + flip / 2)}{{stroke:{face(now)};transform:scaleX(0);animation-timing-function:step-start}}')
            steps.append(f'{percent(start + flip / 2 + .004)}{{stroke:{face(after)};transform:scaleX(0);animation-timing-function:cubic-bezier(0,.4,.3,1)}}')
            if k < count - 1:
                steps.append(f'{percent(start + flip)}{{stroke:{face(after)};transform:none}}')
        steps.append(f'100%{{stroke:{face(state[0])};transform:none}}')
        css.append(f'@keyframes {prefix}{state}{{{"".join(steps)}}}.{prefix}{state}{{animation:{prefix}{state} {total:g}s linear infinite both}}')
    for c in sorted(used_cols):
        css.append(f'.{prefix}c{c}{{transform-origin:{x + (c + .5) * pitch:g}px 0;animation-delay:{c * wave:.3f}s}}')
    return ''.join(css), f'<g fill="none" stroke-width="{pitch * .78:.2f}" stroke-linecap="round">{"".join(body)}</g>'


def document(width, height, title, css, body):
    still = '@media(prefers-reduced-motion:reduce){*{animation:none!important}}'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="t">'
            f'<title id="t">{title}</title><style>{css}{still}</style>{body}</svg>\n')
