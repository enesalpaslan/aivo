import { ApiError } from './client'

/** Sunucunun bilinçli döndürdüğü hatalar (SRS 6.5) yeniden denenmez; yalnızca
 * bağlantı hatası bir kez daha denenir. Böylece hata mesajı beklemeden görünür. */
export function shouldRetry(failureCount: number, error: unknown): boolean {
  return error instanceof ApiError && error.code === 'NETWORK_ERROR' && failureCount < 1
}
