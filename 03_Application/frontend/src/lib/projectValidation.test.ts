import { describe, expect, it } from 'vitest'
import {
  bannedWordsIn,
  durationBounds,
  manualScriptErrors,
  projectErrors,
  scriptErrors,
  splitParagraphs,
  trFold,
  type ProjectDraft,
} from './validation'

const MAX = { YOUTUBE_SHORTS: 60, TIKTOK: 180, INSTAGRAM_REELS: 90 }
const VALID: ProjectDraft = {
  topic: 'Filtre kahve nasıl demlenir?',
  target_platforms: ['INSTAGRAM_REELS', 'TIKTOK'],
  language: 'TR',
  voice: 'TR_FEMALE',
  visual_style: 'MINIMAL',
  target_duration: '45',
}
const errs = (patch: Partial<ProjectDraft>) => projectErrors({ ...VALID, ...patch }, MAX, 15)

describe('proje ön doğrulaması (BR-01, BR-02, BR-18)', () => {
  it('geçerli taslakta hata yok', () => expect(errs({})).toEqual({}))

  it.each([
    ['a'.repeat(9), true],
    ['a'.repeat(10), false],
    [`  ${'a'.repeat(9)}  `, true],
    ['a'.repeat(500), false],
    ['a'.repeat(501), true],
  ])('konu %#', (topic, bad) => expect('topic' in errs({ topic })).toBe(bad))

  it.each([
    [[], true],
    [['TIKTOK'], false],
    [['TIKTOK', 'YOUTUBE_SHORTS', 'INSTAGRAM_REELS'], false],
  ])('platform sayısı %#', (target_platforms, bad) =>
    expect('target_platforms' in errs({ target_platforms })).toBe(bad),
  )

  it.each([
    ['14', true],
    ['15', false],
    ['60', false],
    ['61', true],
    ['30.5', true],
    ['', true],
    ['abc', true],
  ])('YT+TT için süre %s', (target_duration, bad) =>
    expect(
      'target_duration' in
        errs({ target_platforms: ['YOUTUBE_SHORTS', 'TIKTOK'], target_duration }),
    ).toBe(bad),
  )

  it('platform yokken yalnızca alt sınır', () => {
    expect(errs({ target_platforms: [], target_duration: '500' }).target_duration).toBeUndefined()
    expect(errs({ target_platforms: [], target_duration: '10' }).target_duration).toMatch(
      /en az 15/,
    )
    expect(durationBounds([], MAX, 15)).toBeNull()
    expect(durationBounds(['YOUTUBE_SHORTS', 'TIKTOK'], MAX, 15)).toEqual([15, 60])
  })

  it('ses–dil uyuşmazlığı ve boş seçimler', () => {
    expect(errs({ language: 'EN' }).voice).toMatch(/aynı dilde/)
    expect(errs({ voice: '', language: '', visual_style: '' })).toMatchObject({
      voice: 'Seslendireni seç.',
      language: 'Video dilini seç.',
      visual_style: 'Görüntü tarzını seç.',
    })
  })
})

describe('kendi senaryosu (FR-06e)', () => {
  it('boş satırlar (boşluklu olanlar dâhil) paragraf ayırır', () => {
    expect(splitParagraphs('bir\nbirin devamı\n\n \t \n\niki\r\n\r\nüç\n')).toEqual([
      'bir\nbirin devamı',
      'iki',
      'üç',
    ])
    expect(splitParagraphs('   ')).toEqual([])
  })

  const para = (n: number, len = 30) =>
    Array.from({ length: n }, () => 'x'.repeat(len)).join('\n\n')

  it('metin uzunluğu, paragraf sayısı ve uzunluğu', () => {
    expect(manualScriptErrors('Başlık', para(4))).toEqual({})
    expect(manualScriptErrors('Başlık', 'kısa').text).toMatch(/50–1600/)
    expect(manualScriptErrors('Başlık', para(2)).text).toMatch(/şu an 2/)
    expect(manualScriptErrors('Başlık', para(9)).text).toMatch(/3–8/)
    expect(manualScriptErrors('', [para(1, 301), para(2)].join('\n\n'))).toEqual({
      title: 'Video başlığı 1–100 karakter olmalı.',
      text: 'Her paragraf en fazla 300 karakter olabilir.',
    })
  })
})

describe('senaryo düzenleme (FR-07b)', () => {
  const scene = { narration: 'anlatım', visual_description: 'görsel' }
  it('sınırlar', () => {
    expect(scriptErrors({ title: 'B', scenes: [scene, scene, scene] })).toEqual({})
    expect(
      scriptErrors({
        title: 'x'.repeat(101),
        scenes: [scene, { narration: ' ', visual_description: 'g'.repeat(201) }],
      }),
    ).toEqual({
      title: 'Video başlığı 1–100 karakter olmalı.',
      scenes: 'Videoda 3–8 sahne olmalı.',
      'scenes.2.narration': 'Seslendirme metni 1–300 karakter olmalı.',
      'scenes.2.visual_description': 'Ekranda görünecek şey 1–200 karakterle anlatılmalı.',
    })
  })
})

describe('yasaklı kelime işaretleme (BR-13, K-19)', () => {
  it('kelime başı ve Türkçe harf duyarsızlığı', () => {
    expect(bannedWordsIn('Kahvelerimiz artık daha UCUZA, en ucuz! kucuz', ['ucuz'])).toEqual([
      'UCUZA',
      'ucuz',
    ])
    expect(bannedWordsIn('İNDİRİM ve ıslak', ['indirim', 'ISLAK'])).toEqual(['İNDİRİM', 'ıslak'])
    expect(trFold('IŞIK İz')).toBe('ışık iz')
    expect(bannedWordsIn('', ['ucuz'])).toEqual([])
  })
})
