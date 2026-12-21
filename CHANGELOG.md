# Changelog

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/); versões em
[SemVer](https://semver.org/lang/pt-BR/). Antes da 1.0, a API pode mudar entre versões 0.x.

## [Não lançado]

### Alterado

- **Quebra compatibilidade:** saem os prefixos dos testes iniciais ("estilo 2" e "estilo 5").
  Materiais (e a imagem do atlas) `S2_Atlas`, `S5_Toon` e `S5_Outline` passam a `SK_Atlas`,
  `SK_Toon` e `SK_Outline`; os arquivos da Godot passam a `toon.gdshader`, `outline.gdshader`,
  `toon.tres` e `atlas.tres` (de `atlas.tres.template`). Para migrar um projeto Godot:
  1. apague de `res://stylekit/` os `s5_*` e o `s2_atlas.tres` (e os `.uid` deles) e rode
     `install()` de novo;
  2. apague os `*.glb.import` existentes, porque `write_glb_import` não sobrescreve um que já
     existe, e reexporte com o mapa de materiais novo (`{"SK_Toon": "res://stylekit/toon.tres", ...}`);
  3. troque qualquer referência a `res://stylekit/s5_toon.tres` ou `s2_atlas.tres` pelos
     caminhos novos.
- README: o jeito recomendado de importar no Blender passa a ser um script de startup que põe
  o repositório no `sys.path`, no lugar do link simbólico.

## [0.1.0] - 2026-12-18

### Adicionado

- `Palette`: papéis de cor com tons escuro e claro, na ordem fixa do atlas.
- `MeshBuilder`: blocos (chanfrados ou arredondados), cilindros, icosferas, torno, prismas,
  tubos, anéis e garras, com peças marcadas (`tag`), espessura de contorno por região
  (`outline_scale`) e malhas trianguladas em ordem canônica (builds reproduzíveis).
- Estilos `Atlas` (paleta em textura com tons pela normal) e `Toon` (cel-shading e contorno de
  casca invertida).
- `add_expressions`: expressões faciais como shape keys.
- Exportação para a Godot 4: GLB, `lights.json`, arquivos `.import`, alfa do contorno; shaders
  toon e de contorno, materiais e carregador de luzes calibrado; `install()`.
- `tools/fingerprint.py`: impressão digital da geometria de um `.blend`.
- Testes com o `bpy` do PyPI (`uv run pytest`).
