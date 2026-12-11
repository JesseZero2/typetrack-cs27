
import json
from pathlib import Path

# ==========================================
# TYPETRACK - KEYBOARD TEXTURE CUSTOMIZATION
# ==========================================

MODEL_DIR = Path("typetrack_ui/static/models")

SOURCE = MODEL_DIR / "keyboard.gltf"
TEXTURE = MODEL_DIR / "cherrynavy_uv.png"
OUTPUT = MODEL_DIR / "keyboard-textured.gltf"


# Check required files

if not SOURCE.exists():
    raise FileNotFoundError(SOURCE)

if not TEXTURE.exists():
    raise FileNotFoundError(TEXTURE)


# Load the original 3D keyboard

model = json.loads(
    SOURCE.read_text(encoding="utf-8-sig")
)


# Register texture resources

images = model.setdefault("images", [])
textures = model.setdefault("textures", [])
samplers = model.setdefault("samplers", [])


# Add keyboard texture image

image_index = len(images)

images.append({
    "name": "TypeTrack_Keycap_Design",
    "uri": TEXTURE.name
})


# Configure texture filtering

sampler_index = len(samplers)

samplers.append({
    "magFilter": 9729,
    "minFilter": 9987,
    "wrapS": 33071,
    "wrapT": 33071
})


# Create texture

texture_index = len(textures)

textures.append({
    "name": "TypeTrack_Keycap_Texture",
    "source": image_index,
    "sampler": sampler_index
})


# Apply texture to keycap material

found = False

for material in model["materials"]:

    name = material.get("name", "")

    if name.lower() == "keycaps":

        pbr = material.setdefault(
            "pbrMetallicRoughness", {}
        )

        pbr["baseColorTexture"] = {
            "index": texture_index,
            "texCoord": 0
        }

        # White multiplier preserves image colors
        pbr["baseColorFactor"] = [1, 1, 1, 1]

        pbr["metallicFactor"] = 0.0
        pbr["roughnessFactor"] = 0.7

        material["emissiveFactor"] = [0, 0, 0]

        found = True

        print("[SUCCESS] Keycap texture applied.")


if not found:
    raise ValueError("Keycaps material not found.")


# Save the new textured model

OUTPUT.write_text(
    json.dumps(model, indent=4),
    encoding="utf-8"
)

print("--------------------------------")
print("Keyboard customization complete.")
print(f"Created: {OUTPUT}")
print("--------------------------------")
