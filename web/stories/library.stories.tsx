import type { Meta, StoryObj } from '@storybook/react-vite'
import { libraryEmpty, libraryLong, listError, listLoading } from '../src/mocks/handlers'
import { AppAt } from './app-at'

const meta = {
  title: 'Screens/Library',
  render: () => <AppAt route="/" />,
  tags: ['visual-wide'],
} satisfies Meta
export default meta
type Story = StoryObj<typeof meta>

export const Ready: Story = {}
export const Searched: Story = { render: () => <AppAt route="/?q=bread" /> }
export const NothingFits: Story = { render: () => <AppAt route="/?q=apple" /> }
export const Loading: Story = { beforeEach: ({ msw }) => msw.use(listLoading) }
export const Empty: Story = { beforeEach: ({ msw }) => msw.use(...libraryEmpty) }
export const ServerError: Story = { beforeEach: ({ msw }) => msw.use(listError) }
/** 100 models, 48 to a page: scroll to load the next. Not screenshotted: when the next page lands depends on timing. */
export const Long: Story = { beforeEach: ({ msw }) => msw.use(...libraryLong), tags: ['no-visual'] }
export const Phone: Story = { tags: ['visual-phone'] }
