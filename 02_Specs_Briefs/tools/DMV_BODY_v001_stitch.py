from PIL import Image, ImageDraw, ImageFont
import os

OUT_DIR = r"D:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\04_Reviews\DMV_BODY_v001\renders"
V005_PATH = r"D:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\01_References\01_original_references\DMV_body_turnaround_5views_v005.png"

views = ["FRONT", "FRONT_3Q", "RIGHT", "BACK", "REAR_3Q"]

def make_strip(prefix, out_name):
    imgs = [Image.open(os.path.join(OUT_DIR, f"{prefix}_{v}.png")).convert("RGB") for v in views]
    w, h = imgs[0].size
    strip = Image.new("RGB", (w * 5, h), (200, 196, 194))
    for i, im in enumerate(imgs):
        strip.paste(im, (i * w, 0))
    p = os.path.join(OUT_DIR, out_name)
    strip.save(p)
    return strip, p

skin_strip, p_skin = make_strip("skin", "DMV_BODY_v001_five_views_skin.png")
clay_strip, p_clay = make_strip("clay", "DMV_BODY_v001_five_views_clay.png")

v005 = Image.open(V005_PATH).convert("RGB")
tw = 2400
v005_r = v005.resize((tw, int(v005.height * tw / v005.width)), Image.Resampling.LANCZOS)
skin_r = skin_strip.resize((tw, int(skin_strip.height * tw / skin_strip.width)), Image.Resampling.LANCZOS)
clay_r = clay_strip.resize((tw, int(clay_strip.height * tw / clay_strip.width)), Image.Resampling.LANCZOS)

bh = 44
comp = Image.new("RGB", (tw, v005_r.height + skin_r.height + clay_r.height + bh * 3), (24, 24, 28))
draw = ImageDraw.Draw(comp)
try:
    font = ImageFont.truetype("arial.ttf", 22)
except Exception:
    font = ImageFont.load_default()

y = 0
draw.text((20, y + 10), "TARGET REFERENCE: DMV v005 (for silhouette & stance comparison)", fill=(240, 240, 240), font=font)
comp.paste(v005_r, (0, y + bh))
y += bh + v005_r.height

draw.text((20, y + 10), "GENESIS 9 NUDE (PBR SKIN): DMV_BODY_v001 (165.00cm | 91.90 - 58.00 - 94.05 cm | Inseam 79.0cm | Shoulder 38.26cm)", fill=(200, 255, 210), font=font)
comp.paste(skin_r, (0, y + bh))
y += bh + skin_r.height

draw.text((20, y + 10), "GENESIS 9 NUDE (CLAY ANATOMY): DMV_BODY_v001 (Pure Sculpted Surface Check)", fill=(200, 225, 255), font=font)
comp.paste(clay_r, (0, y + bh))

p_comp = os.path.join(OUT_DIR, "DMV_BODY_v001_compare_vs_v005.png")
comp.save(p_comp)
print("SAVED:", p_skin)
print("SAVED:", p_clay)
print("SAVED:", p_comp)
