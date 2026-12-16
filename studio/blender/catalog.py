"""Measure every mocap clip once → motions.json (what each clip *does*), so shot lists can ask for
"jump" or "wave" and get a real clip. Run headless:
  blender -b -P catalog.py -- <bvh_root> <out.json>"""
import json, os, sys
import bpy

root_dir, out = sys.argv[sys.argv.index("--") + 1:][:2]
files = sorted(os.path.join(d, f) for d, _, fs in os.walk(root_dir) for f in fs if f.endswith(".bvh"))
res = json.load(open(out)) if os.path.exists(out) else {}
for k, path in enumerate(files):
    key = os.path.relpath(path, root_dir)
    if key in res:
        continue
    try:
        before = set(bpy.data.objects)
        bpy.ops.import_anim.bvh(filepath=path, rotate_mode="NATIVE", axis_forward="-Z", axis_up="Y", use_fps_scale=True,
                                update_scene_fps=False, update_scene_duration=False)
        a = next(o for o in bpy.data.objects if o not in before)
        f0, f1 = (int(x) for x in a.animation_data.action.frame_range)
        f0 += 2
        P = lambda b: a.matrix_world @ a.pose.bones[b].head
        rows = []
        for f in range(f0, f1 + 1, 2):  # 15 samples/s is enough for stats
            bpy.context.scene.frame_set(f)
            hip, head = P("hip"), P("head")
            lh, rh = P("lHand"), P("rHand")
            rows.append((hip.x, hip.y, hip.z, head.z, lh.z, rh.z, lh.x, lh.y, rh.x, rh.y))
        bpy.data.objects.remove(a)
        for m in list(bpy.data.actions):
            bpy.data.actions.remove(m)
        h0 = rows[0][2] or 1
        n = len(rows); dur = n * 2 / 30
        dist = sum(((rows[i][0] - rows[i - 1][0]) ** 2 + (rows[i][1] - rows[i - 1][1]) ** 2) ** 0.5 for i in range(1, n))
        zs = [r[2] for r in rows]
        hand_above = sum(1 for r in rows if max(r[4], r[5]) > r[3]) / n
        hand_move = sum(abs(rows[i][4] - rows[i - 1][4]) + abs(rows[i][5] - rows[i - 1][5]) for i in range(1, n)) / max(dur, 1e-3) / h0
        res[key] = {"dur": round(dur, 1), "speed": round(dist / max(dur, 1e-3) / h0, 2),
                    "up": round((max(zs) - h0) / h0, 2), "down": round((h0 - min(zs)) / h0, 2),
                    "hands_up": round(hand_above, 2), "hand_move": round(hand_move, 2)}
    except Exception as e:
        res[key] = {"error": str(e)[:80]}
    if k % 50 == 0:
        json.dump(res, open(out, "w")); print("CAT", k, len(files), flush=True)
json.dump(res, open(out, "w")); print("CAT done", len(res), flush=True)
