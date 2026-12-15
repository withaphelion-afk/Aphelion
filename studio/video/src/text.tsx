import React from "react";
/** Split "*accent* words" markup into tokens. */
export const tokens = (s: string) =>
  s.split(/\s+/).filter(Boolean).map((w) => ({ w: w.replace(/\*/g, ""), accent: /^\*.*\*[.,!?]*$/.test(w) || /^\*/.test(w) || /\*$/.test(w) }));

/** Render markup with accent words coloured; usable anywhere static text is needed. */
export const Rich: React.FC<{ text: string; accent: string }> = ({ text, accent }) => {
  let on = false;
  return (
    <>
      {text.split(/(\*)/).map((p, i) => {
        if (p === "*") { on = !on; return null; }
        return <span key={i} style={on ? { color: accent } : undefined}>{p}</span>;
      })}
    </>
  );
};
