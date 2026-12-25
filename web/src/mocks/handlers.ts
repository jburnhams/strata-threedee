// The mock server: MSW handlers for every endpoint the app calls, answering like a healthy server.
// One set serves the jsdom tests (Node, tests/utils/server.ts), Storybook (a service worker,
// .storybook/preview.tsx) and the visual suite (Node, strata-visual.config.ts), so the app's real
// fetch, query and DataView code runs in all three and nothing is a module mock.
//
// The named handlers below each replace one route to put a test, story or screenshot into another
// state: `server.use(listError)` in a test, `msw.use(listError)` in a story's beforeEach,
// `states: { error: [listError] }` in the visual config.
import { delay, HttpResponse, http } from 'msw'
import type { Action, Candidate, Contested, ModelDetail, ModelPage } from '../api'
import { files } from './files'
import { facetsOf, type Held, library, longLibrary, systemNearlyFull as nearlyFull, systemStatus } from './fixtures'

/** What the mock server holds. Writes change it, so a test can reject a model and see it gone. */
export const mock = { models: [...library] }

/** Back to the healthy state: call between tests and stories. */
export function resetMock() {
  mock.models = [...library]
}

// Matched as paths, so they answer whatever origin and base the app runs under.
const at = (path: string) => `*${path}`

/** The endpoints, as the server's paths (src/threedee/server/app.py; the same keys as api.generated.ts). */
export const paths = {
  system: '/api/system',
  models: '/api/models',
  facets: '/api/models/facets',
  model: '/api/models/:id',
  glb: '/api/models/:id/model.glb',
  still: '/api/models/:id/still.png',
  decision: '/api/models/:id/decision',
  sound: '/api/sounds/:id.wav',
  candidates: '/api/models/:id/candidates',
  compare: '/api/compare',
} as const

const refused = (detail: string, status = 400) => HttpResponse.json({ detail }, { status })
const down = () => new HttpResponse(null, { status: 503, statusText: 'Service Unavailable' })
const answer = ({ file: _file, ...m }: Held): ModelDetail => m

/** Serves `GET /api/models` from a list, as library.page does: every word somewhere, then a page after the last id held. */
export function modelPage(url: string, models: Held[]): ModelPage {
  const p = new URL(url).searchParams
  const words = (p.get('q') ?? '').toLowerCase().split(/\s+/).filter(Boolean)
  const said = (m: Held) => [m.name, m.variant, m.category, ...m.aliases, ...m.tags].join(' ')
  const found = models.filter(
    m =>
      m.status === (p.get('status') || 'approved') &&
      (!p.get('category') || m.category === p.get('category')) &&
      (!p.get('pack') || m.pack === p.get('pack')) &&
      words.every(w => said(m).includes(w)) &&
      m.id > Number(p.get('after') ?? 0),
  )
  const items = found.slice(0, Number(p.get('limit') ?? 60))
  return {
    items: items.map(({ id, name, variant, category, status, pack }) => ({ id, name, variant, category, status, pack })),
    next: found.length > items.length ? String(items[items.length - 1].id) : null,
    total: null,
  }
}

const open = (models: Held[]) => models.filter(m => m.status !== 'superseded')
const candidatesOf = (of: Held, models: Held[]): Candidate[] => {
  const same = open(models).filter(m => m.name === of.name)
  return (of.status === 'superseded' ? [of, ...same] : same).map(m => ({
    id: m.id,
    name: m.name,
    variant: m.variant,
    category: m.category,
    status: m.status,
    pack: m.pack,
    preferred: m.preferred,
    answers: m.answers,
    triangles: m.triangles,
    size_bytes: m.size_bytes,
    width: m.width,
    height: m.height,
    depth: m.depth,
    real_size: m.real_size,
    author: m.author,
    pack_title: m.pack_title,
  }))
}
const contested = (models: Held[]): Contested[] => {
  const things = Map.groupBy(
    open(models).filter(m => m.status !== 'rejected'),
    m => m.name,
  )
  return [...things]
    .filter(([, found]) => found.length > 1)
    .map(([name, found]) => ({
      name,
      category: found[0].category,
      models: found.length,
      waiting: found.filter(m => m.status === 'candidate').length,
      ids: found.map(m => m.id),
    }))
}

const find = (id: unknown) => mock.models.find(m => m.id === Number(id))
const missing = (id: unknown) => refused(`There is no model ${String(id)}.`, 404)
const bytes = (base64: string) => Uint8Array.from(atob(base64), c => c.charCodeAt(0))
const binary = (base64: string, type: string) => HttpResponse.arrayBuffer(bytes(base64).buffer, { headers: { 'Content-Type': type } })

export const handlers = [
  http.get(at(paths.sound), () => new HttpResponse(new Uint8Array(), { headers: { 'Content-Type': 'audio/wav' } })),
  http.get(at(paths.system), () => HttpResponse.json(systemStatus)),
  http.get(at(paths.facets), () => HttpResponse.json(facetsOf(mock.models))), // before :id, which it would match
  http.get(at(paths.models), ({ request }) => HttpResponse.json(modelPage(request.url, mock.models))),
  http.get(at(paths.compare), () => HttpResponse.json(contested(mock.models))),
  http.get(at(paths.candidates), ({ params }) => {
    const m = find(params.id)
    return m ? HttpResponse.json(candidatesOf(m, mock.models)) : missing(params.id)
  }),
  http.get(at(paths.model), ({ params }) => {
    const m = find(params.id)
    return m ? HttpResponse.json(answer(m)) : missing(params.id)
  }),
  http.get(at(paths.glb), ({ params }) => {
    const m = find(params.id)
    return m ? binary(files[m.file].glb, 'model/gltf-binary') : missing(params.id)
  }),
  http.get(at(paths.still), ({ params }) => {
    const m = find(params.id)
    return m ? binary(files[m.file].still, 'image/png') : missing(params.id)
  }),
  http.post(at(paths.decision), async ({ params, request }) => {
    const m = find(params.id)
    if (!m) return missing(params.id)
    const { action } = (await request.json()) as { action: Action }
    if (action === 'prefer') {
      if (m.status !== 'approved') return refused(`Only an approved model can be preferred; this one is ${m.status}.`)
      mock.models = mock.models.map(o => (o.name === m.name ? { ...o, preferred: o === m, answers: o === m } : o))
    } else {
      const status = ({ approve: 'approved', reject: 'rejected', reopen: 'candidate' } as const)[action]
      const decisions = [...m.decisions, { status, note: '', actor: 'operator', created: '2026-11-09T10:30:00Z' }]
      mock.models = mock.models.map(o => (o === m ? { ...o, status, preferred: false, answers: false, decisions } : o))
    }
    return HttpResponse.json(answer(find(m.id) as Held))
  }),
]

// States. A request that never answers is "loading"; 503 is a server that is down. The app's query
// client retries once, so an error shows after about a second (tests turn retries off).

export const listLoading = http.get(at(paths.models), () => delay('infinite'))
export const listError = http.get(at(paths.models), down)
/** A library nothing was imported into: both reads the page makes. */
export const libraryEmpty = [
  http.get(at(paths.facets), () => HttpResponse.json(facetsOf([]))),
  http.get(at(paths.models), () => HttpResponse.json(modelPage('http://x/', []))),
]
/** 100 models, three pages of 48. */
export const libraryLong = [
  http.get(at(paths.facets), () => HttpResponse.json(facetsOf(longLibrary))),
  http.get(at(paths.models), ({ request }) => HttpResponse.json(modelPage(request.url, longLibrary))),
]

export const modelLoading = http.get(at(paths.model), () => delay('infinite'))
export const modelError = http.get(at(paths.model), down)
export const glbGone = http.get(at(paths.glb), () => refused('The file of this model is missing. Import its pack again.', 404))
export const decisionFails = http.post(at(paths.decision), down)

export const systemLoading = http.get(at(paths.system), () => delay('infinite'))
export const systemError = http.get(at(paths.system), down)
export const systemNearlyFull = http.get(at(paths.system), () => HttpResponse.json(nearlyFull))
/** A server installed from a wheel (no source commit) whose home folder's disk could not be read. */
export const systemUnread = http.get(at(paths.system), () => HttpResponse.json({ ...systemStatus, commit: null, folders: [] }))
