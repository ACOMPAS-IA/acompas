// Contrato de POST /api/anonymization y POST /api/anonymization/file
// (fichas ACO-024 y ACO-035). ACO-019 autentica la llamada a través del
// cliente centralizado.

import { ApiError, SessionExpiredError, apiRequest } from './client.ts'

// Códigos documentados del endpoint de anonimización (ACO-024, sección 8.4).
// `forbidden` y `auth_unavailable` los admite siempre el cliente.
const ANONYMIZATION_ALLOWED_DETAILS = [
  'invalid_request',
  'text_too_long',
  'anonymization_not_configured',
] as const

// Códigos del endpoint de fichero (ACO-035, sección 8.6) más el 503 que §8.6
// no lista y los tres del endpoint de texto (ficha ACO-057, sección 11).
// `anonymization_failed` se declara por contrato, aunque el 500 llega como
// `request_failed` porque el cuerpo no es JSON (ACO-057, P2).
const FILE_ALLOWED_DETAILS = [
  'file_too_large',
  'unsupported_format',
  'text_too_long',
  'invalid_request',
  'extraction_not_configured',
  'anonymization_not_configured',
  'anonymization_failed',
] as const

export type AnonymizationStatus = 'validado' | 'retenido' | 'ilegible'

export type AnonymizationResult = {
  status: AnonymizationStatus
  confidence: number | null
  anonymized_text: string | null
  entities_count: Record<string, number>
  reason: string | null
}

export type AnonymizeText = (
  text: string,
) => Promise<AnonymizationResult>

export type AnonymizeFile = (file: File) => Promise<AnonymizationResult>

export class AnonymizationError extends Error {
  // Código del backend («text_too_long», «forbidden»…) o «request_failed».
  readonly detail: string

  constructor(detail: string) {
    super(`Anonymization request failed: ${detail}`)
    this.name = 'AnonymizationError'
    this.detail = detail
  }
}

async function requestAnonymization(
  path: string,
  init: RequestInit,
  allowedDetails: readonly string[],
): Promise<AnonymizationResult> {
  try {
    return await apiRequest<AnonymizationResult>(path, init, {
      allowedDetails,
    })
  } catch (error) {
    // SessionExpiredError es subclase de ApiError: se comprueba antes para no
    // ocultar la caducidad de la sesión.
    if (error instanceof SessionExpiredError) throw error
    if (error instanceof ApiError) throw new AnonymizationError(error.detail)
    throw error
  }
}

export async function anonymizeText(
  text: string,
): Promise<AnonymizationResult> {
  return requestAnonymization(
    '/api/anonymization',
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
    },
    ANONYMIZATION_ALLOWED_DETAILS,
  )
}

export async function anonymizeFile(file: File): Promise<AnonymizationResult> {
  const body = new FormData()
  body.append('file', file)

  // Sin `Content-Type`: lo pone el navegador con el boundary del multipart.
  return requestAnonymization(
    '/api/anonymization/file',
    {
      method: 'POST',
      body,
    },
    FILE_ALLOWED_DETAILS,
  )
}
