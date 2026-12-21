// Contrato de documentos anonimizados (ACO-043, ACO-036 y §8.8 de la ficha
// ACO-036). Las llamadas pasan por el cliente centralizado de ACO-019, que
// añade el JWT y traduce los códigos no permitidos a `request_failed`.

import type { AnonymizationResult } from './anonymization.ts'
import { ApiError, SessionExpiredError, apiRequest } from './client.ts'

const UPLOAD_ALLOWED_DETAILS = [
  'invalid_request',
  'file_too_large',
  'unsupported_format',
  'text_too_long',
  'extraction_not_configured',
  'anonymization_not_configured',
  'duplicate_document',
  'limit_exceeded',
  'document_failed',
] as const

const TEXT_UPLOAD_ALLOWED_DETAILS = [
  'invalid_request',
  'text_too_long',
  'anonymization_not_configured',
  'duplicate_document',
  'limit_exceeded',
  'document_failed',
] as const

const LIST_ALLOWED_DETAILS = [
  'invalid_request',
  'document_failed',
] as const

const READ_ALLOWED_DETAILS = [
  'invalid_request',
  'document_not_found',
  'document_failed',
] as const

const MARK_ALLOWED_DETAILS = [
  'invalid_request',
  'document_not_found',
  'document_not_pending',
  'document_invalid',
  'invalid_range',
  'document_failed',
] as const

const VALIDATE_ALLOWED_DETAILS = [
  'invalid_request',
  'document_not_found',
  'document_not_pending',
  'document_invalid',
  'document_failed',
] as const

export type DocumentoEstado = 'pendiente' | 'validado'

export type DocumentoEtiqueta = {
  numero: number
  etiqueta: string
  tipo_entidad: string
  fuente: string
  confirmada: boolean
  posicion_inicio: number
  posicion_fin: number
}

export type DocumentoResponse = {
  documento_id: string
  estado_anon: DocumentoEstado
  posiciones_validas: boolean
  texto: string
  etiquetas: DocumentoEtiqueta[]
}

export type DocumentoListado = {
  documento_id: string
  nombre: string
  estado_anon: DocumentoEstado
  posiciones_validas: boolean
  // Fecha UTC en ISO 8601 sin sufijo de zona (ACO-046 §8.2).
  creado_en: string
}

export type DocumentoGuardado = {
  documento_id: string
}

// El alta responde 201 con `{documento_id}` si guarda el documento, o 200 con
// el resultado de anonimización de ACO-043 si queda retenido o ilegible.
export type AltaDocumento = DocumentoGuardado | AnonymizationResult

export function esDocumentoGuardado(
  value: AltaDocumento,
): value is DocumentoGuardado {
  return 'documento_id' in value
}

export class DocumentsError extends Error {
  readonly detail: string

  constructor(detail: string) {
    super(`Documents request failed: ${detail}`)
    this.name = 'DocumentsError'
    this.detail = detail
  }
}

async function requestDocuments<T>(
  path: string,
  init: RequestInit,
  allowedDetails: readonly string[],
): Promise<T> {
  try {
    return await apiRequest<T>(path, init, { allowedDetails })
  } catch (error) {
    if (error instanceof SessionExpiredError) throw error
    if (error instanceof ApiError) throw new DocumentsError(error.detail)
    throw error
  }
}

export async function uploadDocument(file: File): Promise<AltaDocumento> {
  const body = new FormData()
  body.append('file', file)
  return requestDocuments<AltaDocumento>(
    '/api/documents',
    { method: 'POST', body },
    UPLOAD_ALLOWED_DETAILS,
  )
}

export async function uploadTextDocument(
  text: string,
): Promise<AltaDocumento> {
  return requestDocuments<AltaDocumento>(
    '/api/documents/text',
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
    },
    TEXT_UPLOAD_ALLOWED_DETAILS,
  )
}

export async function listarDocumentos(): Promise<DocumentoListado[]> {
  const response = await requestDocuments<{ documentos: DocumentoListado[] }>(
    '/api/documents',
    { method: 'GET' },
    LIST_ALLOWED_DETAILS,
  )
  return response.documentos
}

export async function getDocument(
  documentoId: string,
): Promise<DocumentoResponse> {
  return requestDocuments<DocumentoResponse>(
    `/api/documents/${encodeURIComponent(documentoId)}`,
    { method: 'GET' },
    READ_ALLOWED_DETAILS,
  )
}

export async function markDocument(
  documentoId: string,
  inicio: number,
  fin: number,
): Promise<DocumentoResponse> {
  return requestDocuments<DocumentoResponse>(
    `/api/documents/${encodeURIComponent(documentoId)}/marks`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ inicio, fin }),
    },
    MARK_ALLOWED_DETAILS,
  )
}

export async function validateDocument(
  documentoId: string,
): Promise<DocumentoResponse> {
  return requestDocuments<DocumentoResponse>(
    `/api/documents/${encodeURIComponent(documentoId)}/validate`,
    { method: 'POST' },
    VALIDATE_ALLOWED_DETAILS,
  )
}
