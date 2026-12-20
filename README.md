# blender-stylekit

Ferramentas para criar assets de jogo low poly **por código** no Blender 5.3 (`bpy`/`bmesh`)
em dois estilos, e levá-los para a Godot 4:

- **atlas** (estilo 2): sombreamento flat e uma textura de paleta com células lisas;
- **toon** (estilo 5): cel-shading em 3 faixas e contorno de casca invertida.

O pacote Python se chama `stylekit`. Ele não traz cores, modelos nem cenas: cada projeto passa
a sua paleta, a tabela de emissivos e as formas. Um exemplo completo (uma cena com casa,
personagens e props nos dois estilos, exportada para a Godot) está no projeto `3d_modeling`
(`style_test/` + `godot_test/`), de onde este pacote foi extraído.

Versão **0.x**: a API ainda deve mudar quando o primeiro jogo usar o pacote.

Testado com Blender 5.3.1 e Godot 4.8.

## Como usar num projeto

O Blender **ignora venvs e `PYTHONPATH`**, e `pip install` também não ajuda: no Arch o Blender
usa o Python do sistema (`/usr/lib/python3.14`, marcado `EXTERNALLY-MANAGED`, sem site de
usuário). O jeito recomendado é um script de startup do Blender que põe o repositório no
`sys.path`. Crie `~/.config/blender/<versão>/scripts/startup/stylekit_path.py`:

```python
"""Put blender-stylekit on sys.path so scripts can `import stylekit`."""

import sys

_REPO = "/caminho/para/blender-stylekit"


def register():
    if _REPO not in sys.path:
        sys.path.append(_REPO)


def unregister():
    if _REPO in sys.path:
        sys.path.remove(_REPO)
```

Com isso, `import stylekit` funciona no Blender aberto (inclusive pelo MCP do Blender) e em
`blender -b --python script.py`, sempre lendo o código do repositório, sem reinstalar. Num
Blender já aberto, uma mudança no pacote só aparece depois de `importlib.reload` ou de
reiniciar.

Com `--factory-startup` o Blender não roda scripts de startup. Nesse caso, ponha o caminho
na linha de comando, antes do `--python`:

```bash
blender -b --factory-startup --python-exit-code 1 \
  --python-expr "import sys; sys.path.append('/caminho/para/blender-stylekit')" \
  --python script.py
```

Para pipelines headless rodados fora do Blender com o `bpy` do PyPI (`uv run python ...`),
o pacote pode ser uma dependência normal: `uv add git+<url>@v0.1.0`.

## Módulos

| Módulo | O que oferece |
|---|---|
| `palette.py` | `Palette(base, toned)`: papéis de cor (hex sRGB), tons escuro/claro (`papel.d`, `papel.l`), `rgb()` linear, `index()`, `hex()`. A ordem dos papéis é fixa (a do atlas) e o máximo é 64 |
| `geo.py` | `MeshBuilder(palette, ...)`: `box` (com chanfro ou `soft`), `cyl`, `ico`, `lathe`, `prism`, `tube`, `rings`, `claw`; `tag()` e `outline_scale()`; auxiliares `T`, `R`, `S`, `ortho`, `oval`, `along`, `frame` |
| `materials.py` | `vertex_color()`, `emissive()`, `material_map(base, tabela_emissivos, palette)` |
| `expressions.py` | `add_expressions(obj, cabeca, tabela)`: shape keys a partir das peças marcadas |
| `styles/atlas.py` | `Atlas(palette, emissivos, organic=...)`: `mb_kwargs` e `finish(mb, nome)` |
| `styles/toon.py` | `Toon(palette, emissivos, no_outline=...)`: `mb_kwargs` e `finish(mb, nome)` (malha + contorno) |
| `godot/export.py` | `export_glb`, `write_outline_alpha`, `write_lights`, `write_glb_import`, `write_atlas_import`, `save_image` |
| `godot/install.py` | `install(projeto_godot, atlas=...)`: copia `godot/src` para `res://stylekit/` |
| `godot/src/` | `s5_toon.gdshader`, `s5_outline.gdshader`, `s5_toon.tres`, `s2_atlas.tres.template`, `lights.gd` |
| `tools/fingerprint.py` | Impressão digital da geometria de um `.blend`, para provar que uma mudança de código não mudou o resultado |

## Uso mínimo

```python
from stylekit.palette import Palette
from stylekit.geo import MeshBuilder, T
from stylekit.styles.toon import Toon

palette = Palette({"wood": "#8A5E3B", "metal": "#4A4A50", "glow": "#FFB45A"}, {"wood": (0.75, 1.15)})
emissive = {"glow": ("glow", 4.0)}               # chave de material -> (cor, força)
style = Toon(palette, emissive)

mb = MeshBuilder(palette, **style.mb_kwargs)
mb.box((0.8, 0.8, 0.8), T(), "wood", chamfer=0.2)
mb.cyl(0.05, 0.3, T(0, 0, 0.8), "glow", mat="glow")
objects = style.finish(mb, "caixote")            # [malha, contorno]
```

Esse trecho é executado pelos testes (`tests/test_readme.py`), então continua funcionando.

## Contrato de atributos

Toda malha finalizada pelo `MeshBuilder` carrega estes dados, que os estilos e o exportador
leem:

| Dado | Tipo | Significado |
|---|---|---|
| `Col` | cor por canto (FLOAT_COLOR) | cor da paleta (linear); no toon exportado, o alfa é a espessura do contorno |
| `role` | int por face | índice do papel em `Palette.roles` |
| `fine` | int por face | 1 em peças pequenas, que ficam sem contorno toon |
| `part` | int por face | índice em `obj["parts"]` (nomes separados por vírgula; `""` = sem marca) |
| `outline` | float por face | fator de espessura do contorno (1 = cheio) |
| slots de material | — | as chaves usadas: `"base"` e as do projeto (`"glow"`, `"eye"`...) |

Nomes de material que a Godot remapeia: `S2_Atlas`, `S5_Toon`, `S5_Outline`, `Emit_<chave>`.

**Builds reproduzíveis:** a malha sai triangulada (quads pelo método "beauty", n-gons por
"ear clip"), com cada face começando no vértice de menor posição e os elementos em ordem
canônica. O chanfro do Blender cria faces numa ordem que muda de um processo para outro; sem
isso, dois builds davam a mesma forma em ordem diferente. Resta uma variação rara em peças que
se sobrepõem exatamente: a triangulação escondida pode mudar, mas os renders saem idênticos.

## Godot

1. Exportar com `godot/export.py`: GLB com câmeras, extras e blend shapes; `lights.json`; os
   `.import` da primeira vez (troca de materiais, LOD automático desligado, atlas sem
   compressão nem mipmaps).
2. `install(projeto, atlas="res://.../atlas.png")` copia shaders, materiais e o `lights.gd`.
   Também dá para rodar fora do Blender:
   `python3 -m stylekit.godot.install /caminho/projeto --atlas res://.../atlas.png`.
3. Na Godot, `const Lights = preload("res://stylekit/lights.gd")` recria ambiente, sol e luzes
   com a conversão calibrada (sol × 1/π, ambiente 1,0, 0,0115 por watt, alcance 6 m).

Os valores do toon (faixas 0,45/0,75/1,0, limiares 0,22/0,6, contorno de 2 cm, cor `#2B1D16`)
estão **fixos** nos dois lados: `styles/toon.py` e `godot/src/*.gdshader`. Se mudar um, mude
o outro.

## Desenvolvimento

O ambiente usa [uv](https://docs.astral.sh/uv/) com Python 3.13 e o `bpy` 5.3.1 do PyPI (o
Blender empacotado como módulo). Os testes rodam sem abrir o Blender:

```bash
uv sync                 # cria .venv (o wheel do bpy tem algumas centenas de MB)
uv run pytest           # testes (os da Godot são pulados se a godot não estiver no PATH)
uv run ruff check .     # lint
```

Os testes da Godot rodam em headless, que usa um renderizador falso e **não compila
shaders**. Mudanças em `godot/src/*.gdshader` precisam ser conferidas numa janela de verdade.
No projeto `3d_modeling`, isso é feito com `godot_test/tools/capture.gd`.

## Limites conhecidos

- `ambient_lum = 0.11` no shader toon depende da luz de ambiente da cena de teste.
- O contorno tem espessura fixa em metros e não se adapta à distância da câmera.
- O `rogue_extract` usa outra convenção de paleta (`palette.png` 8×8 desenhada à mão). Ainda
  não foi migrado.

## Licença

MIT. Veja `LICENSE`.
