---
name: tenet-sprite-gen
description: Geração e pipeline completo de sprites 2D, folhas de animação (idle, walk, run, jump, attack), limpeza de alpha/chroma-key, recoloração de paleta, previews animados e atlas JSON/PNG para Phaser, Godot, Flame e Aseprite usando o motor local Qwen-Image-2.1-Turbo do TeneT (generate_images em lote único) + processamento determinístico 100% CPU (Pillow + NumPy + FFmpeg). Use para "sprite", "spritesheet", "sprite sheet", "atlas de personagem", "animação 2D de jogo" ou "pixel art de personagem".
license: Apache-2.0
---

# TeneT Sprite Gen (`tenet-sprite-gen`)

Pipeline profissional de **sprites 2D e atlas de animação** adaptado para o TeneT Studio:
- **Geração de imagens (ÚNICO handoff de GPU do TeneT):** usa exclusivamente **`generate_images({ items: [...] })`** (ou o provider padrão `tenet` → `~/.local/bin/gen-image --batch -`, Qwen-Image-2.1-Turbo) consolidando todos os estados/sheets em **1 ÚNICO lote**.
- **Processamento determinístico (100% CPU):** recorte de fundo chroma-key (`#FF00FF` magenta ou `#00FF00` verde), multi-pass alpha cleanup sem halo, normalização de baseline/escala, palette swap (`recolor`), GIF de preview, auditoria de movimento e exportação de atlas JSON/PNG (Phaser, Godot, Aseprite).
- **Proibido neste fork:** NÃO use `sprite-gen video`, `video-set`, `video-loop`, `rife-ncnn-vulkan`, `rife install` nem provedores em nuvem (`codex`, `grok`, `higgsfield`, `openai`, `antigravity`, `cloud`).

## Ambiente local

Use o CLI instalado no venv da própria skill:

```bash
SG="<skill-dir>/.venv/bin/sprite-gen"
```

Ou os scripts via `<skill-dir>/.venv/bin/python <skill-dir>/scripts/<script>.py`.

## Fluxo obrigatório (Anchor → Lote Único → Limpeza CPU → Atlas → QA Visual)

1. **Preparar projeto de sprite:**
   ```bash
   $SG prepare --help
   ```
   Defina personagem, estados (`idle`, `walk`, `run`, `jump`, `attack`), grade (`cols × rows`), tamanho da célula e fundo chroma-key sólido (`#FF00FF` para personagens verdes/azuis, `#00FF00` para personagens quentes/magentas).

2. **Gerar anchor + sprite rows em 1 ÚNICO LOTE (`generate_images`):**
   - Chame `generate_images({ items: [...] })` **uma única vez** consolidando todos os sheets necessários (ex.: `anchor.png`, `row-idle.png`, `row-walk.png`, `row-attack.png` — dimensões sempre múltiplos de 32, ex.: `1024x512`, `1024x256`, `1024x1024`).
   - Em todo prompt peça: **fundo sólido flat `#FF00FF` (ou `#00FF00`) sem sombras no chão, sem texto, grade uniforme de N quadros lado a lado com mesma proporção e silhueta consistente**.
   - Se já existir um `anchor.png` aprovado, passe `refs: ["assets/sprites/anchor.png"]` no lote para travar estilo/proporções.
   - *(Opcional via CLI)*: `<skill-dir>/.venv/bin/python <skill-dir>/scripts/tenet_batch_gen.py jobs.json`

3. **Extração, limpeza de alpha/chroma e fatiamento (100% CPU):**
   ```bash
   $SG extract --help
   $SG slice-sheet --help
   ```
   (Ou `scripts/extract_sprite_row_frames.py` / `scripts/slice_sheet_cells.py`.) Remove o fundo chroma-key em múltiplas passadas sem deixar halo colorido e normaliza cada frame.

4. **Montagem de Atlas, Recoloração e Exportação (100% CPU):**
   ```bash
   $SG compose --help
   $SG recolor --help
   $SG export-aseprite --help
   ```
   Gere o spritesheet PNG + JSON de frames compatível com Phaser/Godot/Canvas HTML5 (e variações de cor via `recolor` se pedido).

5. **Preview Animado e Gate de QA Visual (OBRIGATÓRIO):**
   ```bash
   $SG preview --help
   $SG inspect --help
   ```
   Gere o contact sheet PNG e o GIF de animação (`compose_sprite_gif.py` / `preview_animation.py`), e **inspecione OBRIGATORIAMENTE com `view_image`**:
   - Zero halo verde/magenta nas bordas;
   - Pés apoiados na mesma linha de base (sem pulos verticais indesejados);
   - Proporção e estilo consistentes entre todos os frames;
   - Transparência real (`RGBA`) e loop suave.
   Se houver defeito em uma row, corrija os parâmetros de extração/alinhamento ou refaça apenas a row com `generate_images({ is_reroll: true, ... })`.
