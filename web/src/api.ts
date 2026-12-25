// The server's endpoints, typed from the server itself. `./threedee openapi` writes web/openapi.json from the
// FastAPI routes, and `npm run api-types` (strata-react's strata-api-types) turns it into
// api.generated.ts, which is committed and never edited: a route or model change on the Python side
// shows up here as a type error, and CI fails a stale file on both sides (`threedee openapi --check`,
// `npm run api-types:check`).
//
// Reads go through useLoad / useInfiniteLoad and writes through useAsyncAction; both call `api`, a
// createTypedApi over the generated paths, so the path, its {params}, the query, the JSON body and the
// answer are all checked. It puts the app's base before every path (the server gives every page a
// relative <base> back to its root, so the app works behind a reverse proxy at /<prefix>/), and a
// non-2xx answer throws HttpError with the server's own sentence (`detail`) as its `reason`.
import { createTypedApi } from 'strata-react'
import type { paths, Schema } from './api.generated'

export type Folder = Schema<'Folder'>
export type ModelSummary = Schema<'ModelSummary'>
export type ModelDetail = Schema<'ModelDetail'>
export type ModelPage = Schema<'Page_ModelSummary_'>
export type Facets = Schema<'Facets'>
export type Status = ModelSummary['status']
export type Action = Schema<'DecisionIn'>['action']
/** `GET /api/system`: strata-python's SystemInfo plus this app's own numbers (src/threedee/system.py AppNumbers),
 *  merged into one schema by `add_system`, so nothing here is written by hand. */
export type SystemStatus = Schema<'StrataThreedeeSystemInfo'>

export const api = createTypedApi<paths>()

/** The query keys the screens share, so a write can invalidate every read it changes. */
export const keys = {
  system: ['system'],
  models: ['models'],
  facets: ['models', 'facets'],
  model: (id: number) => ['models', 'one', id],
} as const

/** A model's file and its picture: the bytes behind an id never change, so the browser may keep both. */
export const glbUrl = (id: number) => api.url(`/api/models/${id}/model.glb`)
export const soundUrl = (id: number) => api.url(`/api/sounds/${id}.wav`)
export const stillUrl = (id: number, look: Look = 'standard') =>
  api.url(`/api/models/${id}/still.png${look === 'standard' ? '' : `?look=${look}`}`)

/** The ways a model is drawn, in the viewer and as a picture. The first is the one a page opens on. */
export const looks = [
  { value: 'standard', label: 'Standard' },
  { value: 'realistic', label: 'Realistic' },
  { value: 'toon', label: 'Toon' },
  { value: 'flat', label: 'Flat' },
] as const
export type Look = (typeof looks)[number]['value']

export type Exported = 'player' | 'monster' | 'obj'

/** A zip of a model as another program's files: a Quake 2 player or monster, or OBJ. */
export const exportUrl = (id: number, as: Exported) =>
  api.url(`/api/models/${id}/export?${as === 'obj' ? 'format=obj' : `format=md2&kind=${as}`}`)

/** The path another app asks for this model by: its name, and its variant when it has one. */
export function namedPath(m: Pick<ModelSummary, 'name' | 'variant'>): string {
  const variant = m.variant ? `?variant=${encodeURIComponent(m.variant)}` : ''
  return `/api/v1/models/${encodeURIComponent(m.name)}/model.glb${variant}`
}

/** "carrot, chopped": what a model is, in one line. */
export const fullName = (m: Pick<ModelSummary, 'name' | 'variant'>) => (m.variant ? `${m.name}, ${m.variant}` : m.name)

export const statusWords: Record<Status, string> = {
  approved: 'Approved',
  candidate: 'Waiting for a decision',
  rejected: 'Rejected',
  superseded: 'Replaced by a newer version',
}
