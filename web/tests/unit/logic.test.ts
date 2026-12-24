import { readFileSync } from 'node:fs'
import { colorSchemeScript, format } from 'strata-react'
import { describe, expect, it } from 'vite-plus/test'
import { fullName, namedPath } from '../../src/api'
import { facetsOf, library, longLibrary, systemNearlyFull, systemStatus } from '../../src/mocks/fixtures'
import { modelPage } from '../../src/mocks/handlers'
import { describeLibrary } from '../../src/screens/LibraryScreen'
import { choices, describeModel, sizeWords } from '../../src/screens/ModelScreen'
import { describeDisk, homeDisk, ofSize } from '../../src/screens/SystemScreen'

describe('a model in words', () => {
  it('has a name with its variant, and the path an app asks for it by', () => {
    expect(fullName({ name: 'tree', variant: '' })).toBe('tree')
    expect(fullName({ name: 'tree', variant: 'autumn' })).toBe('tree, autumn')
    expect(namedPath({ name: 'pine tree', variant: '' })).toBe('/api/v1/models/pine%20tree/model.glb')
    expect(namedPath({ name: 'tree', variant: 'in autumn' })).toBe('/api/v1/models/tree/model.glb?variant=in%20autumn')
  })

  it('says whether an app is given it, and offers what can be done about that', () => {
    const [preferred, , , , another, waiting, rejected, replaced] = library
    expect(describeModel(preferred)).toBe('An app that asks for “tree” is given this one.')
    expect(choices(preferred)).toEqual(['rejected'])
    expect(describeModel(another)).toBe('It is approved, but another model is given for “tree”.')
    expect(choices(another)).toEqual(['preferred', 'rejected'])
    expect(describeModel(waiting)).toMatch(/^No one has decided/)
    expect(choices(waiting)).toEqual(['approved', 'rejected'])
    expect(describeModel(rejected)).toMatch(/^It was rejected/)
    expect(choices(rejected)).toEqual(['approved'])
    expect(describeModel(replaced)).toMatch(/newer version/)
    expect(choices(replaced)).toEqual([])
  })

  it('gives a size only where the file knows it', () => {
    expect(sizeWords({ width: 0.65, height: 0.2, depth: 1.5, real_size: true })).toBe('65 × 20 × 150 cm')
    expect(sizeWords({ width: 12, height: 20.25, depth: 9, real_size: true })).toBe('12 × 20.3 × 9 m')
    expect(sizeWords({ width: 0.65, height: 0.2, depth: 1.5, real_size: false })).toBeNull()
  })
})

describe('the Library finding', () => {
  it('counts models, things and packs, or says how to begin', () => {
    expect(describeLibrary(facetsOf(library))).toBe(
      `${format.count(5, 'model')} of ${format.count(3, 'thing')}, from ${format.count(2, 'pack')}.`,
    )
    expect(describeLibrary(facetsOf([]))).toMatch(/Run “threedee import”/)
  })
})

describe('the System finding', () => {
  it("reads the home folder's disk and names the threshold crossed", () => {
    expect(homeDisk(systemStatus)).toEqual({ size: 512e9, used: 512e9 - 210.4e9, free: 210.4e9 })
    expect(
      homeDisk({
        ...systemStatus,
        folders: [{ name: 'home', path: '/x', exists: false, free_bytes: null, total_bytes: null }],
      }),
    ).toBeUndefined()
    expect(ofSize(301.6e9, 512e9)).toBe(`${format.bytes(301.6e9, 'GB')} of ${format.bytes(512e9, 'GB')}`)
    expect(describeDisk(systemStatus)).toBe(`Everything is running. The data disk is 59% full, with ${format.bytes(210.4e9)} free.`)
    expect(describeDisk(systemNearlyFull)).toMatch(/^The data disk is 96% full, .* Free space before the next import\.$/)
    const filling = {
      ...systemStatus,
      folders: [{ name: 'home', path: '/x', exists: true, total_bytes: 100, free_bytes: 15 }],
    }
    expect(describeDisk(systemStatus, false)).toBe(
      `The server is not answering. When last read, the data disk was 59% full, with ${format.bytes(210.4e9)} free.`,
    )
    expect(describeDisk(filling)).toBe(`The data disk is 85% full, with ${format.bytes(15)} free. Nothing needs doing yet.`)
    const unread = { ...systemStatus, folders: [] }
    expect(describeDisk(unread)).toBe('Everything is running. The data disk could not be read.')
    expect(describeDisk(unread, false)).toBe('The server is not answering.')
  })
})

describe('the mock server', () => {
  it('pages after the last id held and finds every word somewhere, as library.page does', () => {
    const ids = (q: string, from = library) => modelPage(`http://x/api/models?${q}`, from).items.map(m => m.id)
    expect(ids('')).toEqual([1, 2, 3, 4, 5])
    expect(ids('q=autumn+tree')).toEqual([2])
    expect(ids('status=rejected')).toEqual([7])
    expect(ids('category=food&pack=low-poly')).toEqual([4])
    expect(modelPage('http://x/?limit=48&after=48', longLibrary).next).toBe('96')
    expect(modelPage('http://x/?limit=48&after=96', longLibrary)).toMatchObject({ items: { length: 4 }, next: null })
  })
})

describe('index.html', () => {
  it('inlines the colour-scheme script ThemeProvider expects, so a dark page does not flash light', () => {
    const html = readFileSync(new URL('../../index.html', import.meta.url), 'utf8')
    expect(html).toContain(`<script>${colorSchemeScript()}</script>`)
  })
})
