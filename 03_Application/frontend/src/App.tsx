import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { RouterProvider, type createBrowserRouter } from 'react-router'
import { setUnauthorizedHandler } from './api/client'
import { ME_KEY } from './auth/session'

type AppRouter = ReturnType<typeof createBrowserRouter>

function App({ router }: { router: AppRouter }) {
  const [queryClient] = useState(
    () => new QueryClient({ defaultOptions: { queries: { refetchOnWindowFocus: false } } }),
  )

  useEffect(() => {
    // 401 UNAUTHENTICATED → giriş sayfası (belirteç istemcide silinir).
    setUnauthorizedHandler(() => {
      queryClient.removeQueries({ queryKey: ME_KEY })
      void router.navigate('/giris')
    })
    return () => setUnauthorizedHandler(null)
  }, [router, queryClient])

  return (
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  )
}

export default App
