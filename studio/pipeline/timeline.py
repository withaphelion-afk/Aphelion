"""Mirror of timeline() in video/src/schema.ts — scene frame layout. Keep both in sync."""


def frames(fps: int, transition: int, durations: list[float]):
    durs = [max(transition * 2 + 1, round(d * fps)) for d in durations]
    starts = [sum(durs[:i]) - i * transition for i in range(len(durs))]
    return durs, starts, starts[-1] + durs[-1]
