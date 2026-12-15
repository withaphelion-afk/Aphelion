import { GridBackdrop } from '../App'
import BoltLogo from './BoltLogo'
import { type Product, setProduct } from '../product'

const OPTIONS: { id: Product; name: string; blurb: string; points: string[] }[] = [
  {
    id: 'publisher',
    name: 'Aphelion',
    blurb: 'Publish and schedule reels with approvals and an audit trail.',
    points: ['Upload once, post everywhere', 'Queue & scheduling', 'Roles and approvals'],
  },
  {
    id: 'studio',
    name: 'Aphelion Studio',
    blurb: 'Find viral topics and turn them into animated videos.',
    points: ['Trending topic discovery', 'AI script + voice', 'Animated video rendering'],
  },
]

/** Pre-login screen: pick a product, then continue to sign-in. */
export default function ProductChooser({ onPick }: { onPick: (p: Product) => void }) {
  return (
    <div className="relative flex min-h-screen items-center justify-center bg-ink-950 px-4 py-12">
      <GridBackdrop />
      <div className="relative z-10 w-full max-w-4xl">
        <div className="mb-10 flex flex-col items-center text-center">
          <BoltLogo className="text-mist-50" />
          <h1 className="mt-6 font-display text-[40px] font-light tracking-[-.02em] text-mist-50">
            Where do you want to go?
          </h1>
          <p className="mt-2 text-[16px] text-mist-500">One account works for both. You can switch any time.</p>
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          {OPTIONS.map((o) => (
            <button
              key={o.id}
              type="button"
              onClick={() => {
                setProduct(o.id)
                onPick(o.id)
              }}
              className="surface group p-8 text-left transition hover:border-violet-500"
            >
              <p className="text-[13px] uppercase tracking-[.12em] text-violet-300">
                {o.id === 'studio' ? 'Create' : 'Publish'}
              </p>
              <h2 className="mt-2 font-display text-[28px] text-mist-50">{o.name}</h2>
              <p className="mt-2 text-[15px] leading-[1.6] text-mist-500">{o.blurb}</p>
              <ul className="mt-5 space-y-1.5 text-[14px] text-mist-200">
                {o.points.map((p) => <li key={p}>— {p}</li>)}
              </ul>
              <span className="mt-6 inline-block text-[15px] text-violet-300 group-hover:text-violet-200">
                Continue →
              </span>
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
