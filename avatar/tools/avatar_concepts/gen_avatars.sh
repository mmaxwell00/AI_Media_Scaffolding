#!/bin/bash
# Generate avatar concept looks locally with mflux (FLUX.1-schnell 4-bit).
# Identity held constant: 25-year-old woman, shoulder-length brown hair, brown eyes.
cd /Users/mmaxwell/Claude/voice-agent || exit 1
GEN=".venv-img/bin/mflux-generate"
MODEL="dhairyashil/FLUX.1-schnell-mflux-4bit"
ID="a friendly 25-year-old woman with shoulder-length brown hair and warm brown eyes, facing camera, head and shoulders, plain background"
COMMON="--model $MODEL --base-model schnell --steps 4 --width 768 --height 1024"

gen () { # name seed prompt
  echo ">>> $1 (seed $2)"
  $GEN $COMMON --seed "$2" --output "avatarlab/$1.png" --prompt "$3" \
    2>&1 | grep -viE "it/s\]|s/it\]|^Fetching|Downloading|%\|" | tail -2
}

# Option 1 — Photorealistic (photoreal_1 already generated as the test)
gen photoreal_2 22 "Photorealistic head-and-shoulders portrait of $ID, gentle warm smile, soft three-quarter studio lighting, plain warm-gray background, natural makeup, sharp focus, high detail, digital assistant avatar"
gen photoreal_3 33 "Photorealistic head-and-shoulders portrait of $ID, calm professional neutral expression, even soft lighting, plain cool-gray background, crisp detail, corporate assistant avatar"

# Option 2 — Ready Player Me / stylized 3D
gen rpm_1 11 "Stylized 3D character render, head and shoulders, of $ID, clean modern real-time avatar in Ready Player Me and Pixar style, smooth stylized features, subtle cartoon proportions, warm friendly expression, soft studio lighting, polished game-engine look, virtual assistant avatar"
gen rpm_2 22 "Stylized 3D avatar render, head and shoulders, of $ID, clean low-poly friendly character, smooth shading, big expressive eyes, soft lighting, plain pastel background, real-time virtual assistant avatar"
gen rpm_3 33 "Polished 3D character render, head and shoulders, of $ID, Pixar-like stylized realism, soft subsurface skin, friendly approachable expression, studio lighting, plain background, high-quality virtual avatar"

# Option 3 — Stylized 2D illustration
gen illus_1 11 "Stylized 2D illustrated portrait, head and shoulders, of $ID, modern clean semi-anime cel-shaded style, soft shading, warm friendly expression, crisp linework, simple flat pastel background, digital assistant avatar"
gen illus_2 22 "Stylized 2D portrait, head and shoulders, of $ID, flat modern vector illustration, bold clean shapes, minimal shading, friendly expression, solid soft-color background, app mascot style"
gen illus_3 33 "Stylized 2D illustrated portrait, head and shoulders, of $ID, soft painterly anime-inspired digital illustration, gentle warm expression, delicate shading, muted pastel background, character avatar"

echo "ALL DONE"
ls -1 avatarlab/*.png
