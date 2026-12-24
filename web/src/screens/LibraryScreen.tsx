// The one question: "Is there a model of this?" The finding says how many there are; then the search and the
// narrowing (all held in the URL, so a link opens the same view: ?q=bread&pack=low-poly), then the models as a grid
// of stills that open each one. Stills, not live viewers: a browser allows about sixteen WebGL views at once. The
// library is read a page at a time after the last model held, so a decision between pages cannot make one skip.
import { Link, useSearchParams } from 'react-router'
import {
  apiPage,
  chosenFilters,
  EmptyState,
  FilterBar,
  format,
  InfiniteList,
  PageHeader,
  Skeleton,
  useInfiniteLoad,
  useLoad,
} from 'strata-react'
import { api, type Facets, fullName, keys, type ModelSummary, type Status, statusWords, stillUrl } from '../api'

/** Models per page: a few screens' worth of tiles, small enough that the first page is quick. */
export const PAGE_SIZE = 48

/** The page's finding: how many models, of how many things, from how many packs. */
export function describeLibrary(f: Facets): string {
  if (f.models === 0) return 'The library is empty. Run “threedee import” to fill it with the packs it knows.'
  const packs = f.packs.filter(p => p.models > 0).length
  return `${format.count(f.models, 'model')} of ${format.count(f.concepts, 'thing')}, from ${format.count(packs, 'pack')}.`
}

function Tile({ m }: { m: ModelSummary }) {
  return (
    <Link
      to={`/models/${m.id}`}
      className="grid justify-items-center gap-1 rounded-surface border border-border bg-card p-3 hover:bg-muted"
      aria-label={fullName(m)}
    >
      <img src={stillUrl(m.id)} alt="" width={128} height={128} loading="lazy" className="size-32 object-contain" />
      <span className="max-w-full truncate type-body-sm">{m.name}</span>
      <span className="max-w-full truncate type-caption text-muted-foreground">{m.variant || m.category}</span>
    </Link>
  )
}

const grid = 'grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5'

/** Mirrors the grid: the same tile sizes, so nothing moves when the models arrive. */
function TilesSkeleton({ count = 10 }: { count?: number }) {
  return (
    <div className={grid} aria-hidden>
      {Array.from({ length: count }, (_, i) => (
        <Skeleton key={i} className="h-48 w-full" />
      ))}
    </div>
  )
}

// Approved is what an app is given, so it is what the page shows until a person asks for the rest.
const others: Status[] = ['candidate', 'rejected', 'superseded']
const search = { param: 'q', label: 'Search', placeholder: 'a name, or a word it goes with' }

export function LibraryScreen() {
  const facets = useLoad({ queryKey: keys.facets, queryFn: () => api.get('/api/models/facets') })
  const known = facets.status === 'ready' ? facets.data : undefined
  const fields = [
    {
      param: 'category',
      label: 'Category',
      any: 'Any category',
      options: Object.keys(known?.categories ?? {}).map(c => ({ value: c, label: c })),
    },
    { param: 'pack', label: 'Pack', any: 'Any pack', options: (known?.packs ?? []).map(p => ({ value: p.slug, label: p.title })) },
    { param: 'status', label: 'Status', any: statusWords.approved, options: others.map(s => ({ value: s, label: statusWords[s] })) },
  ]
  const [params] = useSearchParams() // read only: the FilterBar writes these
  const chosen = chosenFilters(params, fields, [], search)

  const list = useInfiniteLoad({
    queryKey: [...keys.models, 'list', chosen],
    queryFn: ({ cursor, signal }) =>
      api.get('/api/models', {
        query: {
          q: chosen.q ?? '',
          category: chosen.category ?? '',
          pack: chosen.pack ?? '',
          status: (chosen.status as Status | undefined) ?? 'approved',
          after: cursor === undefined ? null : Number(cursor),
          limit: PAGE_SIZE,
        },
        signal,
      }),
    itemKey: (m: ModelSummary) => String(m.id),
    ...apiPage<ModelSummary>(),
  })

  return (
    <>
      <PageHeader
        title="Library"
        scope="3D models anyone may use, by name"
        finding={known ? { text: describeLibrary(known) } : undefined}
      />
      <FilterBar label="Narrow the models" fields={fields} search={search} />
      <InfiniteList
        state={list}
        label="Models"
        moreLabel="Show more models"
        scroll="page"
        listClassName={grid}
        skeleton={<TilesSkeleton />}
        moreSkeleton={<TilesSkeleton count={5} />}
        empty={<EmptyState title="No models match">Nothing in the library fits. Try one plain word, such as chair or bread.</EmptyState>}
        end="That is every model that fits."
      >
        {m => <Tile m={m} />}
      </InfiniteList>
    </>
  )
}
