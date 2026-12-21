# blender-stylekit: notas para o Claude

Pacote Python `stylekit` para criar assets low poly por código no Blender 5.3 e levá-los à
Godot 4.8 (estilos atlas e toon). Leia o `README.md` antes de mudar algo. Responda em
português do Brasil; código, docstrings e comentários em inglês.

## Comandos

| Para | Comando |
|---|---|
| Preparar o ambiente | `uv sync` |
| Testes (deve terminar sem falhas) | `uv run pytest` |
| Lint | `uv run ruff check .` |

Os testes usam o `bpy` 5.3.1 do PyPI (Python 3.13) e não precisam do Blender instalado. Os da
Godot são pulados sem a `godot` no PATH e não compilam shaders (headless).

## Regras

- **Builds reproduzíveis.** Toda malha passa por `MeshBuilder.finish`, que triangula, fixa o
  início de cada face e põe os elementos em ordem canônica. Não itere `set` de elementos bmesh
  (a ordem segue o endereço de memória) e não semeie aleatoriedade com somas feitas na ordem dos
  loops. `tests/test_determinism.py` confere isso entre processos.
- **Valores do toon em dois lugares.** `stylekit/styles/toon.py` (BANDS, OUTLINE, OUTLINE_COLOR)
  e `stylekit/godot/src/*.gdshader` precisam bater. Se mudar um, mude o outro.
- **Nomes de material** (`SK_Atlas`, `SK_Toon`, `SK_Outline`, `Emit_<chave>`) são usados pelos
  `.import` da Godot. Não renomeie sem atualizar os consumidores.
- **`godot/src` é a única cópia a editar.** Os projetos recebem cópias pelo `install()`.
- O pacote não pode depender de nada além do que vem com o Blender. Dependências só no grupo
  `dev` do `pyproject.toml`.
- Versão em `stylekit/__init__.py`; registre mudanças no `CHANGELOG.md`.
