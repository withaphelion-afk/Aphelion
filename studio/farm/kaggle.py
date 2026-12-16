"""Free GPU render workers on Kaggle (NVIDIA T4/P100, ~30 GPU-hours/week free).

One-time: kaggle.com → Settings → API → "Create New Token" → save to ~/.kaggle/kaggle.json (never commit it),
then verify your phone number on Kaggle (needed for GPU + internet). `pip install kaggle`.

  python -m farm.kaggle render studio/data/shots/x.json --range 1-300 --quality final   # starts a GPU job
  python -m farm.kaggle fetch  <job>                                                    # downloads its frames
Each job: clones this repo branch, installs Blender + the 3D kit, renders its frame range on GPU (Cycles/OptiX
or Eevee), and returns PNGs. Several jobs = several GPUs in parallel (Kaggle allows a few at once)."""
import argparse, json, subprocess, sys, tempfile, time
from pathlib import Path

REPO = "https://github.com/withaphelion-afk/Aphelion.git"
NOTEBOOK = r'''
import subprocess, os
def sh(c): print(c, flush=True); subprocess.run(c, shell=True, check=True)
sh("apt-get -qq install -y libegl1 libxi6 libxkbcommon0 libsm6 libxrender1 libxxf86vm1 libxfixes3 ffmpeg > /dev/null")
sh("git clone -q --depth 1 -b {branch} {repo} /kaggle/working/A")
sh("cd /tmp && curl -sL https://download.blender.org/release/Blender5.3/blender-5.3.1-linux-x64.tar.xz | tar xJ")
os.environ["BLENDER"] = "/tmp/blender-5.3.1-linux-x64/blender"; os.environ["CI"] = "1"; os.environ["SKIP_TEST"] = "1"
sh("cd /kaggle/working/A/studio && ./setup3d.sh")
sh("cd /kaggle/working/A/studio && .venv/bin/python -m pipeline.chunks render ../{shot} --range {range} --quality {quality}")
sh("cd /kaggle/working && tar cf frames.tar -C A/studio/runs/3d . && rm -rf A")
'''


def user():
    return json.loads((Path.home() / ".kaggle" / "kaggle.json").read_text())["username"]


def render(shot, rng, quality, branch):
    slug = f"aphelion-render-{int(time.time())}"
    d = Path(tempfile.mkdtemp())
    code = NOTEBOOK.format(branch=branch, repo=REPO, shot=shot, range=rng, quality=quality)
    (d / "run.py").write_text(code)
    (d / "kernel-metadata.json").write_text(json.dumps({
        "id": f"{user()}/{slug}", "title": slug, "code_file": "run.py", "language": "python", "kernel_type": "script",
        "is_private": True, "enable_gpu": True, "enable_internet": True}))
    subprocess.run(["kaggle", "kernels", "push", "-p", str(d)], check=True)
    print(f"job: {user()}/{slug}")


def fetch(job, out="runs/3d"):
    while True:
        st = subprocess.run(["kaggle", "kernels", "status", job], capture_output=True, text=True).stdout
        print(st.strip())
        if "complete" in st or "error" in st:
            break
        time.sleep(60)
    tmp = Path(tempfile.mkdtemp())
    subprocess.run(["kaggle", "kernels", "output", job, "-p", str(tmp)], check=True)
    Path(out).mkdir(parents=True, exist_ok=True)
    subprocess.run(["tar", "xf", str(tmp / "frames.tar"), "-C", out], check=True)
    print(f"frames → {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["render", "fetch"]); ap.add_argument("arg")
    ap.add_argument("--range", default="1-99999"); ap.add_argument("--quality", default="final"); ap.add_argument("--branch", default="main")
    a = ap.parse_args()
    render(a.arg, a.range, a.quality, a.branch) if a.cmd == "render" else fetch(a.arg)
