// The app's route tree, in its own module so the app (main.tsx), the jsdom tests (renderRoutes from
// strata-react/testing) and the stories build their routers from the same objects: a test that
// hand-copied the tree would keep passing after the app's routes changed.
//
// Routes are real paths (/models/12), not #hashes: the server answers every page path with the app
// (src/threedee/server/app.py), so a reload or a shared link opens that screen, and anything a person
// would link to (search, filters) lives in the URL's search.
import { RouteError } from 'strata-react'
import type { RouteObject } from 'react-router'
import { CompareScreen } from './screens/CompareScreen'
import { ContestedScreen } from './screens/ContestedScreen'
import { Layout } from './screens/Layout'
import { LibraryScreen } from './screens/LibraryScreen'
import { ModelScreen } from './screens/ModelScreen'
import { NotFoundScreen } from './screens/NotFoundScreen'
import { SettingsScreen } from './screens/SettingsScreen'
import { SystemScreen } from './screens/SystemScreen'

export const routes: RouteObject[] = [
  {
    element: <Layout />,
    // a throw outside the shell's own boundaries shows Strata's page, not the router's
    errorElement: <RouteError />,
    children: [
      { index: true, element: <LibraryScreen /> },
      { path: 'models/:id', element: <ModelScreen /> },
      { path: 'compare', element: <ContestedScreen /> },
      { path: 'compare/:id', element: <CompareScreen /> },
      { path: 'system', element: <SystemScreen /> },
      { path: 'settings', element: <SettingsScreen /> },
      { path: '*', element: <NotFoundScreen /> },
    ],
  },
]
