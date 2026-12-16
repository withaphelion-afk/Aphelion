"""Our presenter character ("Ari"), built from MakeHuman CC0 assets via MPFB. Reusable:
   build_character(look="ari") -> (basemesh, armature)
Looks are just dicts, so new characters = new dict, no modelling."""
import os
import bpy
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.locationservice import LocationService

LOOKS = {
    # South-Asian-leaning young male presenter, our own mix (not based on any real person).
    "ari": dict(macro={"gender": 1.0, "age": 0.45, "muscle": 0.6, "weight": 0.45, "proportions": 0.6, "height": 0.55,
                       "cupsize": 0.5, "firmness": 0.5, "race": {"asian": 0.55, "caucasian": 0.25, "african": 0.2}},
                skin="young_asian_male", eyes="brown", hair="short02", brows="eyebrow001",
                clothes=["male_casualsuit04", "shoes02"], tone=(0.55, 0.34, 0.23), tone_mix=0.6),
    "mira": dict(macro={"gender": 0.0, "age": 0.42, "muscle": 0.5, "weight": 0.45, "proportions": 0.6, "height": 0.5,
                        "cupsize": 0.5, "firmness": 0.5, "race": {"asian": 0.55, "caucasian": 0.25, "african": 0.2}},
                 skin="young_asian_female", eyes="brown", hair="ponytail01", brows="eyebrow010",
                 clothes=["female_casualsuit01", "shoes06"], tone=(0.62, 0.42, 0.31), tone_mix=0.4),
}


def _data(*p):
    return os.path.join(LocationService.get_user_data(), *p)


def _first(folder, ext):
    for f in sorted(os.listdir(folder)):
        if f.endswith(ext):
            return os.path.join(folder, f)
    raise FileNotFoundError(folder)


def build_character(look="ari", rig=True):
    L = LOOKS[look]
    body = HumanService.create_human(macro_detail_dict=L["macro"], feet_on_ground=True)
    arm = HumanService.add_builtin_rig(body, "default") if rig else None  # rig FIRST: clothes/hair then bind to it
    HumanService.set_character_skin(_first(_data("skins", L["skin"]), ".mhmat"), body, skin_type="ENHANCED_SSS")
    HumanService.add_mhclo_asset(_data("eyes", "high-poly", "high-poly.mhclo"), body, asset_type="Eyes", subdiv_levels=0,
                                 alternative_materials={}, material_type="MAKESKIN")
    for typ, name in (("Hair", L["hair"]), ("Eyebrows", L["brows"])):
        HumanService.add_mhclo_asset(_first(_data(typ.lower(), name), ".mhclo"), body, asset_type=typ, subdiv_levels=0)
    for c in L["clothes"]:
        HumanService.add_mhclo_asset(_first(_data("clothes", c), ".mhclo"), body, asset_type="Clothes", subdiv_levels=1)
    _skin_tone(body, L.get("tone"), L.get("tone_mix", 0))
    _brand_textures()
    return body, arm


def _skin_tone(body, rgb, mix):
    """Warm the CC0 skin toward our character's tone via MPFB's colorMixIn input."""
    if not rgb:
        return
    for m in body.data.materials:
        for n in m.node_tree.nodes:
            if n.type == "GROUP" and "colorMixIn" in n.inputs:
                n.inputs["colorMixIn"].default_value = (*rgb, 1)
                n.inputs["colorMixInStrength"].default_value = mix


BRAND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".cache", "3d", "brand")


def _brand_textures():
    """Swap any clothing texture that has a branded version in .cache/3d/brand (made by pipeline/brand.py)."""
    if not os.path.isdir(BRAND_DIR):
        return
    for img in bpy.data.images:
        alt = os.path.join(BRAND_DIR, os.path.basename(img.filepath or ""))
        if img.filepath and os.path.exists(alt):
            img.filepath = alt
            img.reload()
