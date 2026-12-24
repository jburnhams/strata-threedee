// The one question: "Can I change how this looks?" Light or dark is the only setting there is: what the
// server needs to know (its home folder, its database) comes from its environment, not from a page.
import { ColorSchemeChoice, PageHeader } from 'strata-react'

export function SettingsScreen() {
  return (
    <>
      <PageHeader title="Settings" scope="Kept in this browser only" />
      <div className="max-w-xl">
        <ColorSchemeChoice legend="Colour scheme" />
      </div>
    </>
  )
}
