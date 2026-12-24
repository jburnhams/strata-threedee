// The one question: "Is this the model we want, and may an app be given it?" The model itself, to turn round; what
// was decided and the buttons that change it; then what an app asks for to get it, and where it came from.
// The viewer brings three.js, most of a megabyte that no other screen needs, so it is loaded with this page.
import { useQueryClient } from '@tanstack/react-query'
import { lazy, Suspense, useState } from 'react'
import { useParams } from 'react-router'
import {
  AsyncButton,
  ButtonLink,
  DataView,
  EmptyState,
  format,
  PageHeader,
  PropertyList,
  Skeleton,
  TextLink,
  useAsyncAction,
  useLoad,
} from 'strata-react'
import { api, type Decision, fullName, glbUrl, keys, type ModelDetail, namedPath, statusWords, stillUrl } from '../api'

const ModelViewer = lazy(() => import('strata-react/model').then(m => ({ default: m.ModelViewer })))

/** Whether an app that asks for this name is given this model, and if not, why. */
export function describeModel(m: ModelDetail): string {
  if (m.status === 'candidate') return 'No one has decided on it yet, so no app is given it.'
  if (m.status === 'rejected') return 'It was rejected, so no app is given it.'
  if (m.status === 'superseded') return 'Its pack has a newer version, so this one is kept only for apps that already use it.'
  if (m.preferred) return `An app that asks for “${fullName(m)}” is given this one.`
  return `It is approved, but another model is given for “${fullName(m)}”.`
}

/** "65 × 20 × 50 cm" (metres from 3 m up), or nothing when the file's size says nothing about the thing's. */
export function sizeWords(m: Pick<ModelDetail, 'width' | 'height' | 'depth' | 'real_size'>): string | null {
  if (!m.real_size) return null
  const sides = [m.width, m.height, m.depth]
  const [each, unit] = Math.max(...sides) < 3 ? [100, 'cm'] : [1, 'm']
  return `${sides.map(n => format.decimal(n * each)).join(' × ')} ${unit}`
}

export function ModelScreen() {
  const id = Number(useParams().id)
  const load = useLoad({ queryKey: keys.model(id), queryFn: () => api.get('/api/models/{model_id}', { path: { model_id: id } }) })
  return (
    <DataView
      state={load}
      isEmpty={() => false}
      skeleton={<ModelSkeleton />}
      empty={<EmptyState title="No such model">The library has no model with that number.</EmptyState>}
    >
      {m => <ModelView key={m.id} m={m} />}
    </DataView>
  )
}

function ModelSkeleton() {
  return (
    <div className="grid gap-8" aria-hidden>
      <Skeleton className="h-16 w-64" />
      <Skeleton className="aspect-square w-full max-w-md" />
    </div>
  )
}

function ModelView({ m }: { m: ModelDetail }) {
  // DataView puts one element between the shell's grid and these, so the gap between them is set again here.
  return (
    <div className="grid gap-8">
      <PageHeader title={fullName(m)} scope={statusWords[m.status]} finding={{ text: describeModel(m) }} />
      <div className="grid items-start gap-8 md:grid-cols-2">
        <Suspense fallback={<Skeleton className="aspect-square w-full" />}>
          <ModelViewer src={glbUrl(m.id)} still={stillUrl(m.id)} label={fullName(m)} />
        </Suspense>
        <div className="grid gap-8">
          <Decide m={m} />
          <section aria-labelledby="use" className="grid gap-3">
            <h2 id="use" className="type-heading">
              Use it in an app
            </h2>
            <p className="type-body-sm text-muted-foreground">Ask this server for it by name, or by any other name it goes by.</p>
            <code className="overflow-x-auto rounded-control bg-muted p-3 type-body-sm">GET {namedPath(m)}</code>
            <div className="flex flex-wrap gap-3">
              <ButtonLink href={glbUrl(m.id)} download={`${fullName(m)}.glb`} variant="outline">
                Download the GLB
              </ButtonLink>
              <ButtonLink to={`/?q=${encodeURIComponent(m.name)}`} variant="outline">
                Other models of {m.name}
              </ButtonLink>
            </div>
          </section>
          <PropertyList
            label="About this model"
            items={[
              { term: 'Also called', value: m.aliases.join(', ') || null },
              { term: 'Category', value: m.category },
              { term: 'Goes with', value: m.tags.join(', ') || null },
              { term: 'Width, height, depth', value: sizeWords(m) },
              { term: 'Triangles', value: format.integer(m.triangles) },
              { term: 'File', value: format.bytes(m.size_bytes) },
              { term: 'Made by', value: m.author },
              { term: 'Licence', value: m.licence },
              { term: 'Pack', value: m.pack_title },
              { term: 'Source', value: <TextLink href={m.source}>Where it was published</TextLink> },
              { term: 'Added', value: format.dateTime(m.created) },
            ]}
          />
        </div>
      </div>
    </div>
  )
}

const words = {
  approved: { idle: 'Approve', pending: 'Approving…', done: 'Approved' },
  rejected: { idle: 'Reject', pending: 'Rejecting…', done: 'Rejected' },
  preferred: { idle: 'Give this one for its name', pending: 'Choosing…', done: 'Chosen' },
}

/** What a person can do about this model from where it stands: the first is the one to expect. */
export function choices(m: Pick<ModelDetail, 'status' | 'preferred'>): (keyof typeof words)[] {
  if (m.status === 'candidate') return ['approved', 'rejected']
  if (m.status === 'rejected') return ['approved']
  if (m.status === 'superseded') return []
  return m.preferred ? ['rejected'] : ['preferred', 'rejected']
}

/** The buttons. While one works, and while it says it is done, the row stays as it was when it was pressed: a button that vanished under the finger would take the focus and its own news with it. */
function Decide({ m }: { m: ModelDetail }) {
  const queryClient = useQueryClient()
  const [pressed, setPressed] = useState<{ choice: keyof typeof words; row: (keyof typeof words)[] } | null>(null)
  const action = useAsyncAction(async (choice: keyof typeof words) => {
    const path = { model_id: m.id }
    const now =
      choice === 'preferred'
        ? await api.post('/api/models/{model_id}/prefer', { path })
        : await api.post('/api/models/{model_id}/decision', { path, json: { status: choice satisfies Decision } })
    queryClient.setQueryData(keys.model(m.id), now)
    // Choosing one model un-chooses another, and every count may move: read the lot again.
    await queryClient.invalidateQueries({ queryKey: keys.models })
  })
  const row = action.phase === 'idle' || !pressed ? choices(m) : pressed.row
  if (row.length === 0) return null
  return (
    <div className="grid gap-2">
      <div className="flex flex-wrap gap-3">
        {row.map(choice => {
          const mine = pressed?.choice === choice
          return (
            <AsyncButton
              key={choice}
              variant={choice === 'rejected' ? 'outline' : 'default'}
              phase={mine ? action.phase : 'idle'}
              error={mine ? action.error : undefined}
              disabled={!mine && action.phase === 'pending'}
              labels={words[choice]}
              onClick={() => {
                setPressed({ choice, row })
                void action.run(choice)
              }}
            />
          )
        })}
      </div>
      {action.phase === 'error' && <p className="type-body-sm text-danger">{action.error} Nothing was changed.</p>}
    </div>
  )
}
