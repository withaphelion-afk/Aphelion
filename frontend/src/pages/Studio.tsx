/**
 * Aphelion Studio — approve topics, review rendered videos, send them to the Queue.
 * Rendering happens in the studio worker (studio/ in this repo) on your machine.
 */
import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { NavLink } from 'react-router-dom'
import {
  acceptTopic, addTopic, approveTopic, listTopics, redoTopic, refreshMetrics, rejectTopic, videoUrl,
  type StudioTopic,
} from '../api/studio'
import { BANNER_DANGER, BTN_PRIMARY, BTN_QUIET, BTN_DANGER, EYEBROW, FIELD, H1, META, SUB } from '../ui'

const PLATFORMS = ['youtube', 'linkedin', 'instagram'] as const

function useAct() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (fn: () => Promise<unknown>) => fn(),
    onSettled: () => qc.invalidateQueries({ queryKey: ['studio'] }),
  })
}

function Score({ v }: { v: number | null }) {
  if (v == null) return null
  return <span className="rounded-full border border-violet-500/50 bg-violet-900 px-2 py-0.5 text-[12px] text-violet-200">{Math.round(v)}</span>
}

function TopicCard({ t }: { t: StudioTopic }) {
  const act = useAct()
  return (
    <div className="surface p-5">
      <div className="flex items-start justify-between gap-3">
        <p className="text-[17px] text-mist-50">{t.topic}</p>
        <Score v={t.score} />
      </div>
      {t.hook && <p className="mt-2 text-[15px] text-violet-300">“{t.hook}”</p>}
      {t.angle && <p className={`mt-1 ${META}`}>{t.angle}</p>}
      {t.source && <p className="mt-1 text-[12px] text-mist-500">{t.source}</p>}
      <div className="mt-4 flex gap-2">
        <button className={BTN_PRIMARY} disabled={act.isPending} onClick={() => act.mutate(() => approveTopic(t.id))}>Approve</button>
        <button className={BTN_QUIET} disabled={act.isPending} onClick={() => act.mutate(() => rejectTopic(t.id))}>Skip</button>
      </div>
      {act.error && <p className="mt-2 text-[14px] text-danger">{(act.error as Error).message}</p>}
    </div>
  )
}

function ReviewCard({ t }: { t: StudioTopic }) {
  const act = useAct()
  const [src, setSrc] = useState<string | null>(null)
  const [caption, setCaption] = useState(t.caption || t.title || '')
  const [platforms, setPlatforms] = useState<string[]>(['youtube'])
  const [notes, setNotes] = useState('')
  useEffect(() => {
    let url: string | null = null
    videoUrl(t.id).then((u) => { url = u; setSrc(u) }).catch(() => setSrc(null))
    return () => { if (url) URL.revokeObjectURL(url) }
  }, [t.id, t.updated_at])
  const toggle = (p: string) => setPlatforms((xs) => (xs.includes(p) ? xs.filter((x) => x !== p) : [...xs, p]))
  return (
    <div className="surface grid gap-6 p-5 md:grid-cols-[300px_1fr]">
      <div className="aspect-[9/16] w-full overflow-hidden rounded-lg bg-ink-900">
        {src ? <video src={src} controls playsInline className="h-full w-full object-cover" /> : <p className={`p-4 ${META}`}>Loading video…</p>}
      </div>
      <div className="flex flex-col gap-4">
        <div>
          <p className={EYEBROW}>Ready for review</p>
          <p className="mt-1 text-[20px] text-mist-50">{t.title || t.topic}</p>
        </div>
        <label className="text-[14px] text-mist-200">Caption (first line = YouTube title)
          <textarea className={`${FIELD} mt-1 min-h-[110px]`} value={caption} onChange={(e) => setCaption(e.target.value)} />
        </label>
        <div className="flex flex-wrap gap-2">
          {PLATFORMS.map((p) => (
            <button key={p} type="button" onClick={() => toggle(p)}
              className={`rounded-full border px-3 py-1 text-[14px] ${platforms.includes(p) ? 'border-violet-500 bg-violet-500/20 text-mist-50' : 'border-line text-mist-500'}`}>
              {p}
            </button>
          ))}
        </div>
        <div className="flex flex-wrap gap-2">
          <button className={BTN_PRIMARY} disabled={act.isPending || !platforms.length}
            onClick={() => act.mutate(() => acceptTopic(t.id, platforms, caption))}>Approve → auto-post ~6 PM IST</button>
          <button className={BTN_DANGER} disabled={act.isPending} onClick={() => act.mutate(() => rejectTopic(t.id))}>Discard</button>
        </div>
        <div className="flex gap-2">
          <input className={FIELD} placeholder="What to change? e.g. punchier hook, female voice, fewer lists" value={notes} onChange={(e) => setNotes(e.target.value)} />
          <button className={BTN_QUIET} disabled={act.isPending || !notes.trim()} onClick={() => act.mutate(() => redoTopic(t.id, notes))}>Redo</button>
        </div>
        {act.error && <p className="text-[14px] text-danger">{(act.error as Error).message}</p>}
      </div>
    </div>
  )
}

function Row({ t }: { t: StudioTopic }) {
  const act = useAct()
  const label: Record<string, string> = { approved: 'Queued for render', rendering: 'Rendering…', failed: 'Failed', accepted: 'Scheduled', rejected: 'Skipped' }
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line py-3">
      <div className="min-w-0">
        <p className="truncate text-[15px] text-mist-50">{t.title || t.topic}</p>
        {t.error && <p className="text-[13px] text-danger">{t.error.slice(0, 160)}</p>}
        {t.posts.map((p) => (
          <span key={p.id} className="mr-3 text-[13px] text-mist-500">
            {p.platform}: {p.status}{p.status === 'posted' ? ` · ${p.views} views · ${p.likes} likes` : ''}
            {p.url && <> · <a className="text-violet-300 underline" href={p.url} target="_blank" rel="noreferrer">open</a></>}
          </span>
        ))}
      </div>
      <div className="flex items-center gap-2">
        <span className={META}>{label[t.status] ?? t.status}</span>
        {t.status === 'failed' && <button className={BTN_QUIET} onClick={() => act.mutate(() => approveTopic(t.id, t.feedback))}>Retry</button>}
      </div>
    </div>
  )
}

export default function Studio() {
  const { data = [], isLoading, error } = useQuery({ queryKey: ['studio'], queryFn: listTopics, refetchInterval: 10_000 })
  const act = useAct()
  const [idea, setIdea] = useState('')
  const by = (...s: string[]) => data.filter((t) => s.includes(t.status))
  const proposed = by('proposed').sort((a, b) => (b.score ?? 0) - (a.score ?? 0))
  const review = by('review')
  const working = by('approved', 'rendering', 'failed')
  const done = by('accepted', 'rejected').slice(0, 30)

  return (
    <div className="mx-auto max-w-[1280px]">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className={H1}>Studio</h1>
          <p className={SUB}>Approve topics → the worker renders them → approve the video → it is scheduled at the next best slot (~6 PM IST) in the <NavLink to="/queue" className="underline">Queue</NavLink>.</p>
        </div>
        <button className={BTN_QUIET} onClick={() => act.mutate(refreshMetrics)}>Refresh YouTube stats</button>
      </div>
      {(error || act.error) && <div className={`${BANNER_DANGER} mt-6 text-danger-soft`}>{((error || act.error) as Error).message}</div>}

      <form className="mt-8 flex gap-2" onSubmit={(e) => { e.preventDefault(); if (idea.trim()) act.mutate(() => addTopic(idea.trim()).then(() => setIdea(''))) }}>
        <input className={FIELD} placeholder="Add your own topic idea…" value={idea} onChange={(e) => setIdea(e.target.value)} />
        <button className={BTN_PRIMARY} type="submit">Add</button>
      </form>

      {isLoading && <p className={`mt-8 ${META}`}>Loading…</p>}

      {review.length > 0 && (
        <section className="mt-10">
          <h2 className="mb-4 text-[22px] text-mist-50">Videos to review ({review.length})</h2>
          <div className="grid gap-4">{review.map((t) => <ReviewCard key={t.id} t={t} />)}</div>
        </section>
      )}

      <section className="mt-10">
        <h2 className="mb-4 text-[22px] text-mist-50">Topic ideas ({proposed.length})</h2>
        {proposed.length === 0 ? (
          <p className={META}>No new ideas. Run <code className="text-mist-200">./scout.sh --push</code> in studio/, or add one above.</p>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">{proposed.map((t) => <TopicCard key={t.id} t={t} />)}</div>
        )}
      </section>

      {working.length > 0 && (
        <section className="mt-10">
          <h2 className="mb-2 text-[22px] text-mist-50">In production</h2>
          {working.map((t) => <Row key={t.id} t={t} />)}
          {by('approved').length > 0 && by('rendering').length === 0 && (
            <p className={`mt-3 ${META}`}>Waiting for the worker. Start it with <code className="text-mist-200">./worker.sh</code> in studio/.</p>
          )}
        </section>
      )}

      {done.length > 0 && (
        <section className="mt-10">
          <h2 className="mb-2 text-[22px] text-mist-50">History</h2>
          {done.map((t) => <Row key={t.id} t={t} />)}
        </section>
      )}
    </div>
  )
}
