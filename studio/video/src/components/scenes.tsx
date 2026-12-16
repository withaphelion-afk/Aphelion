import { AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate } from "remotion";
import { enter, lerp, stagger, POP, SMOOTH, clamp } from "../motion";
import { tokens, Rich } from "../text";
import { Camera } from "./Camera";
import { ThemeT } from "../schema";

type P = { d: number; theme: ThemeT };
const pad: React.CSSProperties = { justifyContent: "center", alignItems: "center", padding: "0 80px" };
const glow = (c: string) => `0 0 40px ${c}66, 0 8px 30px rgba(0,0,0,.5)`;

/** Words slam in one by one, then the screen shakes on the last one. */
export const Hook: React.FC<P & { text: string }> = ({ text, d, theme }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const ws = tokens(text); const per = Math.min(7, Math.floor((d * 0.4) / ws.length));
  const last = per * (ws.length - 1);
  const flash = interpolate(f, [last, last + 4, last + 14], [0, 0.18, 0], clamp);
  return (
    <Camera d={d} impactAt={last + 3}>
      <AbsoluteFill style={pad}>
        <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", gap: "0 28px", fontSize: 118, fontWeight: 900, lineHeight: 1.08, textAlign: "center", textTransform: "uppercase", letterSpacing: -2 }}>
          {ws.map((t, i) => { const s = enter(f, fps, i * per, POP);
            return <span key={i} style={{ display: "inline-block", color: t.accent ? theme.accent : theme.fg, opacity: Math.min(1, s * 2),
              transform: `scale(${interpolate(s, [0, 1], [2.4, 1])})`, filter: `blur(${(1 - Math.min(1, s)) * 14}px)`,
              textShadow: t.accent ? glow(theme.accent) : "0 8px 30px rgba(0,0,0,.5)" }}>{t.w}</span>; })}
        </div>
      </AbsoluteFill>
      <AbsoluteFill style={{ background: "white", opacity: flash }} />
    </Camera>
  );
};

/** Lines rise in with per-word stagger; accent words glow. */
export const Kinetic: React.FC<P & { lines: string[] }> = ({ lines, d, theme }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  return (
    <Camera d={d}>
      <AbsoluteFill style={{ ...pad, alignItems: "flex-start", gap: 26 }}>
        {lines.map((l, li) => { const at = stagger(li, lines.length, d);
          return <div key={li} style={{ display: "flex", flexWrap: "wrap", gap: "0 22px", fontSize: 86, fontWeight: 800, lineHeight: 1.12 }}>
            {tokens(l).map((t, wi) => { const s = enter(f, fps, at + wi * 2);
              return <span key={wi} style={{ display: "inline-block", opacity: s, color: t.accent ? theme.accent : theme.fg,
                transform: `translateY(${(1 - s) * 70}px) rotate(${(1 - s) * 6}deg)`, textShadow: t.accent ? glow(theme.accent) : undefined }}>{t.w}</span>; })}
          </div>; })}
      </AbsoluteFill>
    </Camera>
  );
};

/** Number counts up inside a filling ring. */
export const Stat: React.FC<P & { value: number; prefix: string; suffix: string; label: string }> = (p) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const prog = lerp(f, [4, Math.min(p.d * 0.55, 80)], [0, 1]);
  const n = p.value * prog; const dec = Number.isInteger(p.value) ? 0 : 1;
  const s = enter(f, fps); const done = enter(f, fps, Math.min(p.d * 0.55, 80), POP);
  const R = 330, C = 2 * Math.PI * R;
  return (
    <Camera d={p.d} impactAt={Math.round(Math.min(p.d * 0.55, 80))}>
      <AbsoluteFill style={pad}>
        <svg width={800} height={800} style={{ position: "absolute", transform: `rotate(-90deg) scale(${0.7 + 0.3 * s})` }}>
          <circle cx={400} cy={400} r={R} stroke="rgba(255,255,255,.1)" strokeWidth={26} fill="none" />
          <circle cx={400} cy={400} r={R} stroke={p.theme.accent} strokeWidth={26} fill="none" strokeLinecap="round"
            strokeDasharray={C} strokeDashoffset={C * (1 - prog)} style={{ filter: `drop-shadow(0 0 24px ${p.theme.accent})` }} />
        </svg>
        <div style={{ fontSize: 190, fontWeight: 900, color: p.theme.fg, transform: `scale(${1 + 0.12 * done - 0.12 * Math.min(1, done)})`, letterSpacing: -4 }}>
          {p.prefix}{n.toLocaleString(undefined, { maximumFractionDigits: dec, minimumFractionDigits: dec })}{p.suffix}
        </div>
        <div style={{ position: "absolute", top: 1330, fontSize: 58, fontWeight: 800, textAlign: "center", padding: "0 100px", opacity: enter(f, fps, 10), color: p.theme.fg }}>
          <Rich text={p.label} accent={p.theme.accent} />
        </div>
      </AbsoluteFill>
    </Camera>
  );
};

/** Numbered items drop in one at a time, the current one highlighted. */
export const List: React.FC<P & { title: string; items: string[] }> = ({ title, items, d, theme }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const starts = items.map((_, i) => 10 + stagger(i, items.length, d - 10, 0.75));
  const cur = starts.filter((s) => f >= s).length - 1;
  return (
    <Camera d={d}>
      <AbsoluteFill style={{ ...pad, alignItems: "stretch", gap: 30 }}>
        <div style={{ fontSize: 76, fontWeight: 900, color: theme.fg, opacity: enter(f, fps), textTransform: "uppercase" }}><Rich text={title} accent={theme.accent} /></div>
        {items.map((it, i) => { const s = enter(f, fps, starts[i]); const on = i === cur;
          return <div key={i} style={{ display: "flex", alignItems: "center", gap: 30, opacity: s * (on ? 1 : 0.5), transform: `translateX(${(1 - s) * 200}px) scale(${on ? 1.03 : 1})`,
            background: on ? `${theme.accent}22` : "rgba(255,255,255,.04)", border: `3px solid ${on ? theme.accent : "transparent"}`, borderRadius: 28, padding: "26px 34px" }}>
            <div style={{ fontSize: 64, fontWeight: 900, color: theme.accent, minWidth: 70 }}>{i + 1}</div>
            <div style={{ fontSize: 54, fontWeight: 800, color: theme.fg }}><Rich text={it} accent={theme.accent} /></div>
          </div>; })}
      </AbsoluteFill>
    </Camera>
  );
};

/** Two sides slam in from the edges with a VS badge popping between them. */
export const Compare: React.FC<P & { left: { title: string; points: string[] }; right: { title: string; points: string[] } }> = ({ left, right, d, theme }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const side = (x: typeof left, from: number, c: string, delay: number) => { const s = enter(f, fps, delay);
    return <div style={{ width: "100%", transform: `translateY(${(1 - s) * from}px)`, opacity: s, background: `${c}1f`, border: `4px solid ${c}`, borderRadius: 36, padding: 44 }}>
      <div style={{ fontSize: 70, fontWeight: 900, color: c, textTransform: "uppercase" }}>{x.title}</div>
      {x.points.map((p, i) => <div key={i} style={{ fontSize: 46, fontWeight: 800, color: theme.fg, marginTop: 18, opacity: enter(f, fps, delay + 8 + i * 6) }}>• {p}</div>)}
    </div>; };
  const vs = enter(f, fps, 16, POP);
  return (
    <Camera d={d} impactAt={18}>
      <AbsoluteFill style={{ ...pad, flexDirection: "column", gap: 40 }}>
        {side(left, -500, theme.accent2, 0)}
        <div style={{ fontSize: 110, fontWeight: 900, color: theme.fg, transform: `scale(${vs}) rotate(${(1 - vs) * -40}deg)`, textShadow: glow(theme.accent) }}>VS</div>
        {side(right, 500, theme.accent, 8)}
      </AbsoluteFill>
    </Camera>
  );
};

/** Pattern interrupt: one giant word zooms through. */
export const BigWord: React.FC<P & { word: string; sub: string }> = ({ word, sub, d, theme }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const s = enter(f, fps, 0, POP);
  return (
    <Camera d={d} impactAt={4}>
      <AbsoluteFill style={pad}>
        <div style={{ fontSize: Math.min(300, 1900 / Math.max(3, word.length)), fontWeight: 900, color: theme.accent, textTransform: "uppercase", letterSpacing: -6,
          transform: `scale(${interpolate(s, [0, 1], [4, 1])}) rotate(${(1 - s) * 8}deg)`, opacity: Math.min(1, s * 3), textShadow: glow(theme.accent) }}>{word}</div>
        {sub && <div style={{ fontSize: 56, fontWeight: 800, color: theme.fg, marginTop: 30, opacity: enter(f, fps, 12), textAlign: "center" }}><Rich text={sub} accent={theme.accent} /></div>}
      </AbsoluteFill>
    </Camera>
  );
};

/** Closing line + pulsing call to action. */
export const Outro: React.FC<P & { text: string; cta: string }> = ({ text, cta, d, theme }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const s = enter(f, fps, 0, SMOOTH); const b = enter(f, fps, 14, POP);
  const pulse = 1 + 0.04 * Math.sin((f / fps) * Math.PI * 2.2);
  return (
    <Camera d={d}>
      <AbsoluteFill style={{ ...pad, gap: 70 }}>
        <div style={{ fontSize: 92, fontWeight: 900, color: theme.fg, textAlign: "center", opacity: s, transform: `translateY(${(1 - s) * 60}px)` }}><Rich text={text} accent={theme.accent} /></div>
        <div style={{ fontSize: 58, fontWeight: 900, color: "#000", background: theme.accent, borderRadius: 999, padding: "30px 70px",
          transform: `scale(${b * pulse})`, boxShadow: glow(theme.accent) }}>{cta}</div>
      </AbsoluteFill>
    </Camera>
  );
};

const stroke = (w: number): React.CSSProperties => ({ WebkitTextStroke: `${w}px #000`, paintOrder: "stroke fill" });

/** Title card (frame 0 is already a complete, readable thumbnail): two-tone question + bobbing "?" badge.
 *  Words then pulse one by one as they are spoken. */
export const TitleCard: React.FC<P & { text: string }> = ({ text, d, theme }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const ws = tokens(text); const per = Math.max(4, Math.floor((d * 0.45) / ws.length));
  return (
    <Camera d={d} impactAt={per * ws.length}>
      <AbsoluteFill style={{ alignItems: "center", paddingTop: 330, padding: "330px 60px 0" }}>
        <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", gap: "0 26px", fontSize: 124, fontWeight: 900, lineHeight: 1.02, textAlign: "center", textTransform: "uppercase", letterSpacing: -2 }}>
          {ws.map((t, i) => { const p = enter(f, fps, i * per, POP); const pulse = 1 + 0.12 * Math.max(0, 1 - Math.abs(p - 1) * 6) * (p < 1.05 ? p : 1);
            return <span key={i} style={{ display: "inline-block", color: t.accent ? theme.accent : "#fff", ...stroke(16),
              transform: `scale(${f < i * per ? 1 : pulse})`, textShadow: "0 10px 30px rgba(0,0,0,.7)" }}>{t.w}</span>; })}
        </div>
        <div style={{ marginTop: 40, width: 150, height: 150, borderRadius: 75, background: "#E5252A", color: "#fff", fontSize: 120, fontWeight: 900,
          display: "flex", alignItems: "center", justifyContent: "center", boxShadow: "0 10px 40px rgba(0,0,0,.6)", transform: `translateY(${Math.sin(f / 6) * 10}px) rotate(${Math.sin(f / 9) * 8}deg)` }}>?</div>
      </AbsoluteFill>
    </Camera>
  );
};

/** Huge italic payoff number, e.g. "108 KM/H → 0" + small sub line. */
export const BigStat: React.FC<P & { text: string; sub: string }> = ({ text, sub, d, theme }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const s = enter(f, fps, 3, POP); const s2 = enter(f, fps, 14);
  return (
    <Camera d={d} impactAt={6}>
      <AbsoluteFill style={{ ...pad, flexDirection: "column", gap: 20 }}>
        <div style={{ fontSize: text.length > 10 ? 150 : 210, fontWeight: 900, fontStyle: "italic", color: theme.accent, textAlign: "center", lineHeight: 0.95,
          letterSpacing: -4, ...stroke(18), transform: `scale(${interpolate(s, [0, 1], [2.2, 1])}) rotate(-4deg)`, opacity: Math.min(1, s * 2),
          textShadow: "0 12px 40px rgba(0,0,0,.8)", textTransform: "uppercase" }}>{text}</div>
        {sub && <div style={{ fontSize: 62, fontWeight: 900, color: "#fff", textTransform: "uppercase", textAlign: "center", ...stroke(12), opacity: s2, transform: `translateY(${(1 - s2) * 40}px)` }}>
          <Rich text={sub} accent={theme.accent} /></div>}
      </AbsoluteFill>
    </Camera>
  );
};

/** Picture-only beat: the image + punch captions carry it (fast cuts between big moments). */
export const Punch: React.FC<P> = () => null;
