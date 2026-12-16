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
                clothes=["male_casualsuit04", "shoes02"]),
    "mira": dict(macro={"gender": 0.0, "age": 0.42, "muscle": 0.5, "weight": 0.45, "proportions": 0.6, "height": 0.5,
                        "cupsize": 0.5, "firmness": 0.5, "race": {"asian": 0.55, "caucasian": 0.25, "african": 0.2}},
                 skin="young_asian_female", eyes="brown", hair="ponytail01", brows="eyebrow010",
                 clothes=["female_casualsuit01", "shoes06"]),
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
    HumanService.set_character_skin(_first(_data("skins", L["skin"]), ".mhmat"), body, skin_type="ENHANCED_SSS")
    HumanService.add_mhclo_asset(_data("eyes", "high-poly", "high-poly.mhclo"), body, asset_type="Eyes", subdiv_levels=0,
                                 alternative_materials={}, material_type="MAKESKIN")
    for typ, name in (("Hair", L["hair"]), ("Eyebrows", L["brows"])):
        HumanService.add_mhclo_asset(_first(_data(typ.lower(), name), ".mhclo"), body, asset_type=typ, subdiv_levels=0)
    for c in L["clothes"]:
        HumanService.add_mhclo_asset(_first(_data("clothes", c), ".mhclo"), body, asset_type="Clothes", subdiv_levels=1)
    arm = HumanService.add_builtin_rig(body, "default") if rig else None
    return body, arm
