"""Free GPU render workers on Kaggle (NVIDIA T4/P100, ~30 GPU-hours/week free).

One-time: kaggle.com → Settings → API → "Generate New Token" (a KGAT_… token), then
`./scripts/secrets.sh set KAGGLE_API_TOKEN` and `./scripts/secrets.sh set KAGGLE_USERNAME` (never commit them).
Verify your phone number on Kaggle (needed for GPU + internet). `pip install -U kaggle` (1.8+ reads KAGGLE_API_TOKEN).
An old ~/.kaggle/kaggle.json still works as a fallback.

  python -m farm.kaggle render studio/data/shots/x.json --range 1-300 --quality final   # starts a GPU job
  python -m farm.kaggle fetch  <job>                                                    # downloads its frames
Each job: clones this repo branch, installs Blender + the 3D kit, renders its frame range on GPU (Cycles/OptiX
or Eevee), and returns PNGs. Several jobs = several GPUs in parallel (Kaggle allows a few at once)."""
import argparse, json, os, subprocess, sys, tempfile, time
from pathlib import Path

SECRETS = Path(__file__).resolve().parents[2] / "secrets.local.env"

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


def _load_env():
    """KAGGLE_API_TOKEN / KAGGLE_USERNAME from the environment, else from the git-ignored secrets.local.env."""
    if SECRETS.exists():
        for line in SECRETS.read_text().splitlines():
            k, _, v = line.partition("=")
            if k.strip() in ("KAGGLE_API_TOKEN", "KAGGLE_USERNAME") and v.strip():
                os.environ.setdefault(k.strip(), v.strip().strip('"\''))


def user():
    _load_env()
    if os.environ.get("KAGGLE_USERNAME"):
        return os.environ["KAGGLE_USERNAME"]
    legacy = Path.home() / ".kaggle" / "kaggle.json"
    if legacy.exists():
        return json.loads(legacy.read_text())["username"]
    sys.exit("Set KAGGLE_API_TOKEN and KAGGLE_USERNAME (./scripts/secrets.sh set …)")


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
    _load_env()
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
