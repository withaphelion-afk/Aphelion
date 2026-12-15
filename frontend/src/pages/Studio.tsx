/**
 * Aphelion Studio — topic → script → voice → animated video.
 * The render worker lives in the aphelion-studio repo and talks to this
 * backend over HTTP; this page is where you approve topics and videos.
 */
const STAGES = [
  { name: 'Topics', note: 'Trending ideas waiting for your approval' },
  { name: 'Scripts', note: 'Hook, beats and voiceover written by Claude' },
  { name: 'Renders', note: 'Animated videos waiting for your approval' },
]

export default function Studio() {
  return (
    <div className="mx-auto max-w-[1280px]">
      <h1 className="font-display text-[40px] font-light tracking-[-.02em] text-mist-50">Studio</h1>
      <p className="mt-2 text-[16px] text-mist-500">
        Approved videos land in the Queue as drafts, ready to publish.
      </p>
      <div className="mt-10 grid gap-4 md:grid-cols-3">
        {STAGES.map((s) => (
          <div key={s.name} className="surface p-6">
            <h2 className="text-[20px] text-mist-50">{s.name}</h2>
            <p className="mt-1 text-[14px] text-mist-500">{s.note}</p>
            <p className="mt-6 text-[14px] text-mist-500">Nothing here yet.</p>
          </div>
        ))}
      </div>
    </div>
  )
}
