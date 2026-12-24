import { describe, expect, it } from 'vite-plus/test'
import { openApp, screen, waitFor } from '../utils/render'

describe('Settings', () => {
  it('changes the colour scheme', async () => {
    const { user } = openApp('/settings')
    await user.click(screen.getByRole('radio', { name: 'Dark' }))
    await waitFor(() => expect(document.documentElement).toHaveClass('dark'))
  })
})
