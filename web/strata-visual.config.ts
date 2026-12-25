// The visual suite, run by strata-react's own runner (`strata-visual`, from strata-react/visual):
// Playwright Chromium screenshots, light and dark, compared with committed baselines in
// tests/visual/baselines/ by pixelmatch. Two targets:
//
// - storybook: every story of the built Storybook (each screen in each server state);
// - app: the production build served as the Python server would (history fallback), each route at
//   a wide and a phone viewport, with every request answered in Node by the same MSW handlers the
//   jsdom tests use. Its one extra state is a decision the server refuses, which a story cannot reach
//   without a click; it writes nothing to the mock server, so shots cannot affect each other.
//
// `npm run test:visual` builds both and compares; `npm run test:visual:update` writes new
// baselines. Look at a diff in tests/visual/output/ before accepting it.
import { defineVisualConfig } from 'strata-react/visual'
import { decisionFails, handlers } from './src/mocks/handlers'

// The clock is frozen: the System screen's "up 4 h" is the time since the server started, which moves every run otherwise.
export default defineVisualConfig({
  time: '2026-11-09T12:00:00Z',
  storybook: 'storybook-static',
  // Pages at once. The compare screens draw several 3D models in software on a CI runner, and with the default 4 they
  // were still drawing after the runner's 15 s wait.
  concurrency: 2,
  app: {
    dir: 'dist-visual',
    handlers,
    viewports: ['wide', 'phone'],
    routes: [
      { name: 'library', path: '/' },
      {
        name: 'model',
        path: '/models/3',
        states: {
          ready: [],
          failed: {
            handlers: [decisionFails],
            setup: async page => {
              await page.getByRole('button', { name: 'Put back to waiting' }).click()
              await page.getByText('Nothing was changed').waitFor()
            },
          },
        },
      },
      { name: 'contested', path: '/compare' },
      { name: 'compare', path: '/compare/1' },
      { name: 'system', path: '/system' },
      { name: 'settings', path: '/settings' },
    ],
  },
})
