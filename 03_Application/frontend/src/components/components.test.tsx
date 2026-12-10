import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { ApiError } from '../api/client'
import { ERROR_MESSAGES } from '../lib/errorMessages'
import { FormField } from './FormField'
import { EmptyState, ErrorState, LoadingState } from './StateViews'

describe('durum bileşenleri', () => {
  it('yükleniyor durumu erişilebilir durum metni taşır', () => {
    render(<LoadingState />)
    expect(screen.getByRole('status')).toHaveTextContent('Yükleniyor…')
  })

  it('boş durum verilen metni gösterir', () => {
    render(<EmptyState message="Henüz proje yok." />)
    expect(screen.getByText('Henüz proje yok.')).toBeInTheDocument()
  })

  it('hata durumu ApiError mesajını uyarı kutusunda gösterir', () => {
    render(<ErrorState error={new ApiError(409, 'QUOTA_EXCEEDED')} />)
    expect(screen.getByRole('alert')).toHaveTextContent(ERROR_MESSAGES.QUOTA_EXCEEDED)
  })

  it('bilinmeyen hatada genel mesaj gösterir', () => {
    render(<ErrorState error={new Error('iç ayrıntı')} />)
    expect(screen.getByRole('alert')).toHaveTextContent(ERROR_MESSAGES.INTERNAL_ERROR)
    expect(screen.getByRole('alert')).not.toHaveTextContent('iç ayrıntı')
  })
})

describe('form alanı (SRS 6.1: hata alanın yanında)', () => {
  it('etiketle bağlı alan ve hatasız durum', () => {
    render(<FormField label="E-posta" name="email" />)
    const input = screen.getByLabelText('E-posta')
    expect(input).toHaveAttribute('name', 'email')
    expect(input).not.toHaveAttribute('aria-invalid', 'true')
  })

  it('sunucu alan hatasını alanın yanında gösterir', () => {
    const error = new ApiError(400, 'VALIDATION_ERROR', { email: 'EMAIL_ALREADY_EXISTS' })
    render(<FormField label="E-posta" name="email" error={error} />)
    const input = screen.getByLabelText('E-posta')
    expect(input).toHaveAttribute('aria-invalid', 'true')
    expect(input).toHaveAccessibleDescription(ERROR_MESSAGES.EMAIL_ALREADY_EXISTS)
  })

  it('başka alanın hatası bu alanda gösterilmez', () => {
    const error = new ApiError(400, 'VALIDATION_ERROR', { password: 'VALIDATION_ERROR' })
    render(<FormField label="E-posta" name="email" error={error} />)
    expect(screen.getByLabelText('E-posta')).not.toHaveAttribute('aria-invalid', 'true')
  })
})
