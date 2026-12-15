"""Synthesises the SFX kit with ffmpeg (no downloads, no licences). Run once; cached in assets/sfx."""
import subprocess
from pathlib import Path

SFX = Path(__file__).resolve().parent.parent / "assets" / "sfx"

RECIPES = {
    # filtered noise with a fast swell = whoosh for transitions
    "whoosh": "anoisesrc=d=0.45:c=pink:a=0.6,highpass=f=300,lowpass=f=4500,"
              "afade=t=in:d=0.22:curve=exp,afade=t=out:st=0.22:d=0.23:curve=exp",
    # short sine drop = pop for impacts
    "pop": "sine=f=900:d=0.12,asetrate=24000*0.8,aresample=24000,afade=t=out:st=0.02:d=0.1",
    # sub boom for the hook impact
    "boom": "sine=f=55:d=0.7,afade=t=out:st=0.05:d=0.65:curve=exp,volume=2.5",
    # rising tone for the outro
    "riser": "anoisesrc=d=1.2:c=white:a=0.3,bandpass=f=2000:w=1500,afade=t=in:d=1.1:curve=exp,afade=t=out:st=1.1:d=0.1",
}


def ensure() -> dict[str, Path]:
    SFX.mkdir(parents=True, exist_ok=True)
    out = {}
    for name, graph in RECIPES.items():
        p = SFX / f"{name}.wav"
        if not p.exists():
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", graph, "-ar", "24000", "-ac", "1", str(p)], check=True)
        out[name] = p
    return out


if __name__ == "__main__":
    print({k: str(v) for k, v in ensure().items()})
