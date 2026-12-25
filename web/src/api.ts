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
export type Candidate = Schema<'Candidate'>
export type Contested = Schema<'Contested'>
export type Level = Schema<'LevelOut'>['level']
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
  candidates: (id: number) => ['models', 'candidates', id],
  contested: ['models', 'contested'],
} as const

/** `path?key=value`, leaving out what is the server's default. */
function withQuery(path: string, asked: Record<string, string>): string {
  const query = Object.entries(asked)
    .filter(([, value]) => value)
    .map(([key, value]) => `${key}=${encodeURIComponent(value)}`)
  return query.length ? `${path}?${query.join('&')}` : path
}

// What the server does when no level is asked for: a file is sent medium, for viewing; an export is made from the full one.
const fileDetail = (level: Level) => (level === 'medium' ? '' : level)
const exportDetail = (level: Level) => (level === 'full' ? '' : level)

/** A model's file and its picture: the bytes behind an id never change, so the browser may keep both. */
export const soundUrl = (id: number) => api.url(`/api/sounds/${id}.wav`)
export const glbUrl = (id: number, level: Level = 'medium') =>
  api.url(withQuery(`/api/models/${id}/model.glb`, { detail: fileDetail(level) }))
export const stillUrl = (id: number, look: Look = 'standard', level: Level = 'full') =>
  api.url(withQuery(`/api/models/${id}/still.png`, { look: look === 'standard' ? '' : look, detail: exportDetail(level) }))

/** How much of a model to have: all of it, or a copy with fewer triangles. */
export const levels = [
  { value: 'full', label: 'Full' },
  { value: 'medium', label: 'Medium' },
  { value: 'low', label: 'Low' },
] as const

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
export const exportUrl = (id: number, as: Exported, level: Level = 'full') =>
  api.url(
    withQuery(`/api/models/${id}/export`, {
      format: as === 'obj' ? 'obj' : 'md2',
      kind: as === 'obj' ? '' : as,
      detail: exportDetail(level),
    }),
  )

/** The path another app asks for this model by: its name, and its variant when it has one. */
export function namedPath(m: Pick<ModelSummary, 'name' | 'variant'>): string {
  return withQuery(`/api/v1/models/${encodeURIComponent(m.name)}/model.glb`, { variant: m.variant })
}

/** "carrot, chopped": what a model is, in one line. */
export const fullName = (m: Pick<ModelSummary, 'name' | 'variant'>) => (m.variant ? `${m.name}, ${m.variant}` : m.name)

export const statusWords: Record<Status, string> = {
  approved: 'Approved',
  candidate: 'Waiting for a decision',
  rejected: 'Rejected',
  superseded: 'Replaced by a newer version',
}
