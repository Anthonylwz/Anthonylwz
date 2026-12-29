"""Render public-only GitHub metrics without external packages or image services."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone, timedelta
import json
import os
from pathlib import Path
import sys
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]
OWNER = 'Anthonylwz'
sys.path.insert(0, str(ROOT / 'scripts'))
from flipdot import THEMES, document
from profile_typography import lettering

WIDTH, ROW, DISC = 840, 46, 24


def fetch_public_repositories():
    """Use the public user endpoint, then defensively exclude any private record."""
    repositories = []
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'Anthonylwz-profile-metrics', 'X-GitHub-Api-Version': '2022-11-28'}
    if os.environ.get('GITHUB_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GITHUB_TOKEN']
    page = 1
    while True:
        url = f'https://api.github.com/users/{OWNER}/repos?type=owner&per_page=100&page={page}'
        batch = None
        for attempt in range(3):
            try:
                with urlopen(Request(url, headers=headers), timeout=30) as response:
                    batch = json.load(response)
                break
            except (HTTPError, URLError, TimeoutError):
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
        if not isinstance(batch, list):
            raise ValueError('The public repositories endpoint returned unexpected data.')
        repositories.extend(r for r in batch if not r.get('private', True) and r.get('owner', {}).get('login', '').lower() == OWNER.lower())
        if len(batch) < 100:
            return repositories
        page += 1


def render(repositories, theme):
    """Una ficha por repositorio: las filas son el lenguaje principal de cada uno."""
    projects = [r for r in repositories if r['name'].lower() != OWNER.lower() and not r.get('fork', False) and not r.get('private', True)]
    languages = Counter(r['language'] for r in projects if r.get('language')).most_common()
    updated = datetime.now(timezone(timedelta(hours=-5))).strftime('%d/%m/%Y')
    colors = THEMES[theme]
    height = max(190, 24 + ROW * len(languages))
    start, end = 520, 784
    most = max((count for _, count in languages), default=1)
    pitch = min(30, (end - start) / most)
    radius = min(DISC, pitch * .82) / 2
    # Las fichas giran en ola: aparecen al llegar y se dan la vuelta al cerrar el ciclo.
    css = ('@keyframes z{0%{transform:scaleX(0)}3%,96%{transform:none}100%{transform:scaleX(0)}}'
           '.r{transform-box:fill-box;transform-origin:center;animation:z 12s ease-in-out infinite both}')
    body = lettering(len(projects), 0, 112, 132, colors['on'], 800, -4)[0]
    body += lettering('repositorios públicos', 4, 156, 24, colors['mid'], 400, .2)[0]
    top = (height - ROW * len(languages)) / 2
    for i, (name, count) in enumerate(languages):
        middle = top + ROW * (i + .5)
        label = 'Notebooks' if name == 'Jupyter Notebook' else name
        body += lettering(label, start - 20, middle + 8, 24, colors['on'], 400, .1, 'end')[0]
        body += lettering(count, WIDTH - 4, middle + 8, 24, colors['mid'], 600, 0, 'end')[0]
        for n in range(count):
            delay = n * .07 + i * .12
            body += f'<circle class="r" style="animation-delay:{delay:.2f}s" cx="{start + pitch * (n + .5):.1f}" cy="{middle:.1f}" r="{radius:.1f}" fill="{colors["disc"]}"/>'
    summary = ', '.join(f'{name} {count}' for name, count in languages)
    return document(WIDTH, f'{height:g}', f'{len(projects)} repositorios públicos por lenguaje principal: {summary}. Actualizado el {updated}.', css, body)


if __name__ == '__main__':
    data = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')) if len(sys.argv) > 1 else fetch_public_repositories()
    for theme in THEMES:
        (ROOT / 'assets' / f'codigo-{theme}.svg').write_text(render(data, theme), encoding='utf-8', newline='\n')
    print('Updated assets/codigo-*.svg from public repository data.')
