from pathlib import Path
from PIL import Image, ImageDraw

OUT_DIR = Path("dist/Assets")
OUT_DIR.mkdir(parents=True, exist_ok=True)

SIZE = 512
img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)

# Rounded dark slate background
draw.rounded_rectangle(
    [16, 16, SIZE - 16, SIZE - 16],
    radius=96,
    fill=(18, 24, 38, 255),
)

draw.arc(
    [176, 96, 336, 276],
    start=180,
    end=360,
    fill=(56, 189, 248, 255),
    width=34,
)
draw.rectangle([176, 186, 210, 248], fill=(56, 189, 248, 255))
draw.rectangle([302, 186, 336, 248], fill=(56, 189, 248, 255))

draw.rounded_rectangle(
    [136, 232, 376, 412],
    radius=36,
    fill=(241, 245, 249, 255),
)

draw.ellipse([232, 286, 280, 334], fill=(18, 24, 38, 255))
draw.polygon(
    [(246, 320), (266, 320), (274, 372), (238, 372)],
    fill=(18, 24, 38, 255),
)

targets = {
    "StoreLogo.png": (50, 50),
    "Square44x44Logo.png": (44, 44),
    "Square150x150Logo.png": (150, 150),
}

for filename, dims in targets.items():
    resized = img.resize(dims, Image.Resampling.LANCZOS)
    resized.save(OUT_DIR / filename, format="PNG")
    print(f"Saved {OUT_DIR / filename} ({dims[0]}x{dims[1]})")