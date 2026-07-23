"""Assemble the avatar gallery: compress each concept to JPEG, inline as data URIs."""
import base64, json, pathlib, subprocess, tempfile

HERE = pathlib.Path(__file__).parent
LAB = HERE / "avatarlab"

GROUPS = [
    dict(title="1 — Photorealistic", tag="highest effort", tagClass="hard",
         note="Realistic human face. Highest fidelity, but real-time on your Mac is the unproven part "
              "(CoreML MuseTalk) and it carries uncanny-valley / identity considerations.",
         files=[("photoreal_1", "Photoreal A"), ("photoreal_2", "Photoreal B"), ("photoreal_3", "Photoreal C")]),
    dict(title="2 — Ready Player Me / 3D", tag="lowest effort · recommended", tagClass="win",
         note="Stylized 3D character. Guaranteed real-time and local, near-zero compute, lip-sync driven "
              "for free from the misaki phonemes your voice stack already produces. No uncanny valley.",
         files=[("rpm_1", "3D A"), ("rpm_2", "3D B"), ("rpm_3", "3D C")]),
    dict(title="3 — Stylized 2D", tag="middle · art-gated", tagClass="mid",
         note="Illustrated / anime portrait. Distinctive and brandable; timeline is driven by art "
              "rather than engineering, and AI lip-sync on non-photoreal faces is less reliable.",
         files=[("illus_1", "2D A"), ("illus_2", "2D B"), ("illus_3", "2D C")]),
]

def to_jpeg_datauri(png: pathlib.Path) -> str:
    with tempfile.TemporaryDirectory() as td:
        jpg = pathlib.Path(td) / (png.stem + ".jpg")
        # sips: resize longest side to 900px and convert to JPEG to keep the page light
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "82",
                        "-Z", "900", str(png), "--out", str(jpg)],
                       check=True, capture_output=True)
        return "data:image/jpeg;base64," + base64.b64encode(jpg.read_bytes()).decode()

groups_out = []
for g in GROUPS:
    items = []
    for stem, name in g["files"]:
        png = LAB / f"{stem}.png"
        if not png.exists():
            print(f"MISSING {png.name}")
            continue
        items.append(dict(id=stem, name=name, img=to_jpeg_datauri(png)))
    groups_out.append(dict(title=g["title"], tag=g["tag"], tagClass=g["tagClass"],
                           note=g["note"], items=items))

payload = json.dumps(dict(groups=groups_out))
(HERE / "avatars.json").write_text(payload)

tpl = (HERE / "template_avatars.html").read_text()
out = tpl.replace("/*__DATA__*/", payload)
(HERE / "avatar-concepts.html").write_text(out)
print(f"{sum(len(g['items']) for g in groups_out)} images · page {len(out)/1e6:.2f} MB")
