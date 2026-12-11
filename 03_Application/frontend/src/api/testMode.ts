import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiError, apiFetch } from './client'

export interface TestClock {
  now: string
}

export const TEST_CLOCK_KEY = ['test-clock'] as const

/** C-07: test modu kapalıysa sunucu 404 döner → `null` (kutu gösterilmez). */
export function useTestClock() {
  return useQuery({
    queryKey: TEST_CLOCK_KEY,
    queryFn: async () => {
      try {
        return await apiFetch<TestClock>('/api/test/clock')
      } catch (error) {
        if (error instanceof ApiError && error.status === 404) return null
        throw error
      }
    },
  })
}

/** C-07b: uygulama saatini ileri al (sunucu zamanlayıcıyı hemen tetikler). */
export function useAdvanceClock() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (minutes: number) =>
      apiFetch<TestClock>('/api/test/clock/advance', { method: 'POST', body: { minutes } }),
    onSuccess: (clock) => {
      client.setQueryData(TEST_CLOCK_KEY, clock)
      // Saatle değişen her şey (yayın durumları, bildirimler…) yeniden okunur.
      void client.invalidateQueries({ predicate: (q) => q.queryKey[0] !== TEST_CLOCK_KEY[0] })
    },
  })
}
