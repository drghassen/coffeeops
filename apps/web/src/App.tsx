import { useCallback, useState } from 'react'
import {
  QueryClient,
  QueryClientProvider,
} from '@tanstack/react-query'
import Login from './features/auth/Login'
import AppLayout from './components/layout/AppLayout'
import Dashboard from './features/dashboard/Dashboard'
import IncidentExplorer from './features/incidents/IncidentExplorer'
import LogExplorer from './features/logs/LogExplorer'
import type { Page } from './components/layout/AppLayout'
import type { Scope, Summary } from './lib/api'

type Session = {
  token: string
  summary: Summary
}

type WorkspaceProps = {
  session: Session
  onLogout: () => void
}

function Workspace({
  session,
  onLogout,
}: WorkspaceProps) {
  const [page, setPage] = useState<Page>('overview')
  const [scope, setScope] = useState<Scope>('real')

  const [queryClient] = useState(() => new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
        refetchOnWindowFocus: false,
        staleTime: 0,
      },
      mutations: {
        retry: false,
      },
    },
  }))

  function logout() {
    queryClient.clear()
    onLogout()
  }

  return (
    <QueryClientProvider client={queryClient}>
      <AppLayout
        page={page}
        onNavigate={setPage}
        onLogout={logout}
      >
        {page === 'overview' ? (
          <Dashboard
            token={session.token}
            initialSummary={session.summary}
            scope={scope}
            onScopeChange={setScope}
            onLogout={logout}
          />
        ) : page === 'incidents' ? (
          <IncidentExplorer
            token={session.token}
            scope={scope}
            onScopeChange={setScope}
            onLogout={logout}
          />
        ) : (
          <LogExplorer
            token={session.token}
            scope={scope}
            onScopeChange={setScope}
            onLogout={logout}
          />
        )}
      </AppLayout>
    </QueryClientProvider>
  )
}

export default function App() {
  const [session, setSession] = useState<Session | null>(null)

  const logout = useCallback(() => {
    setSession(null)
  }, [])

  if (!session) {
    return (
      <Login
        onLogin={(token, summary) =>
          setSession({ token, summary })
        }
      />
    )
  }

  return <Workspace session={session} onLogout={logout} />
}
