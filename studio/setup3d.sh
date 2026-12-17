#!/usr/bin/env bash
# One-time 3D setup for the laptop's Blender (safe to re-run). Downloads go to studio/.cache/3d/.
#   ./setup3d.sh
set -euo pipefail
cd "$(dirname "$0")"
B="${BLENDER:-$(command -v blender || echo /snap/bin/blender)}"
[ -x "$B" ] || { echo "Blender not found: sudo snap install blender --classic"; exit 1; }
C=.cache/3d; mkdir -p "$C"
[ -x .venv/bin/python ] || python3 -m venv .venv
if [ -n "${CI:-}" ]; then .venv/bin/pip install -q pillow numpy; else .venv/bin/pip install -q -r requirements.txt; fi  # Pillow etc. for check sheets / branding
get(){ [ -s "$C/$1" ] || { echo "▶ downloading $1"; curl -fL --retry 3 -o "$C/$1.part" "$2" && mv "$C/$1.part" "$C/$1"; }; }
# MPFB: free MakeHuman character builder for Blender (GPL code, CC0 assets)
get mpfb.zip "https://extensions.blender.org/download/sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/add-on-mpfb-v2.0.18.zip"
get mh_system_assets.zip "https://files2.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip"
get faceunits01.zip "https://files2.makehumancommunity.org/functional/faceunits01.zip"  # CC0 face controls (expressions, blinks, lips)
# CMU motion capture library (free to use), ~2,600 clips; used from Phase 2
get cmu_bvh.zip "https://archive.org/download/cmu-ecstasy-motion-bvh-poser-friendly-2012/CMU_EcstasyMotion_BVH-Poser-friendly-2012.zip"
[ -d "$C/cmu" ] || unzip -q -o "$C/cmu_bvh.zip" -d "$C/cmu"
echo "▶ installing MPFB into $("$B" -b --version 2>/dev/null | head -1)"
"$B" -b --command extension install-file -r user_default -e "$C/mpfb.zip" >/dev/null
for pack in mh_system_assets faceunits01; do
  "$B" -b --python-expr "import bpy; bpy.ops.mpfb.load_pack(filepath='$(pwd)/$C/$pack.zip')" >/dev/null
done
echo "▶ branded shirt"
.venv/bin/python -m pipeline.brand
[ -n "${SKIP_TEST:-}" ] && exit 0
echo "▶ test render (8 check frames)"
.venv/bin/python -m pipeline.blender data/shots/gate2.json --check 8
echo "✅ 3D ready. Open runs/3d/gate2/check.jpg"
