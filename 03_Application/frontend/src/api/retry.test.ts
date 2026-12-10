import { describe, expect, it } from 'vitest'
import { ApiError } from './client'
import { shouldRetry } from './retry'

describe('sorgu yeniden deneme kuralı', () => {
  it('yalnızca bağlantı hatası bir kez denenir', () => {
    expect(shouldRetry(0, new ApiError(0, 'NETWORK_ERROR'))).toBe(true)
    expect(shouldRetry(1, new ApiError(0, 'NETWORK_ERROR'))).toBe(false)
    expect(shouldRetry(0, new ApiError(500, 'INTERNAL_ERROR'))).toBe(false)
    expect(shouldRetry(0, new Error('x'))).toBe(false)
  })
})
