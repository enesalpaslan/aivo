/** v1 adresi → v2 adresi (K-87). `LegacyRedirect` `:id` ve sorgu dizesini korur. */
export const LEGACY_REDIRECTS: [from: string, to: string][] = [
  ['marka-profili', '/markam'],
  ['projeler', '/videolar'],
  ['projeler/yeni', '/videolar/yeni'],
  ['projeler/:id', '/videolar/:id'],
  ['yayinlar', '/paylasimlar'],
  ['yayinlar/:id', '/paylasimlar/:id'],
  ['onay-bekleyenler', '/paylasimlar/kontrol'],
  ['onay-bekleyenler/:id', '/paylasimlar/kontrol/:id'],
  ['seriler', '/otomatik-planlar'],
  ['seriler/yeni', '/otomatik-planlar/yeni'],
  ['seriler/:id', '/otomatik-planlar/:id'],
  ['seriler/:id/duzenle', '/otomatik-planlar/:id/duzenle'],
  ['sosyal-hesaplar', '/hesaplar'],
]
