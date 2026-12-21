import { afterEach, describe, expect, it, vi } from 'vitest'

const { apiRequestMock } = vi.hoisted(() => ({
  apiRequestMock: vi.fn(),
}))

vi.mock('./client.ts', async (importOriginal) => {
  const actual = await importOriginal<typeof import('./client.ts')>()
  return {
    ...actual,
    apiRequest: apiRequestMock,
  }
})

import { ApiError, SessionExpiredError } from './client.ts'
import {
  DocumentsError,
  esDocumentoGuardado,
  getDocument,
  listarDocumentos,
  markDocument,
  uploadDocument,
  uploadTextDocument,
  validateDocument,
  type DocumentoListado,
  type DocumentoResponse,
} from './documents.ts'

const DOCUMENT: DocumentoResponse = {
  documento_id: '03600000-0000-4000-8000-000000000001',
  estado_anon: 'pendiente',
  posiciones_validas: true,
  texto: 'Paciente: [PACIENTE].',
  etiquetas: [
    {
      numero: 1,
      etiqueta: '[PACIENTE]',
      tipo_entidad: 'PACIENTE',
      fuente: 'presidio',
      confirmada: true,
      posicion_inicio: 10,
      posicion_fin: 21,
    },
  ],
}

afterEach(() => {
  apiRequestMock.mockReset()
})

describe('uploadTextDocument', () => {
  it('envía el texto al alta de documentos', async () => {
    apiRequestMock.mockResolvedValue({ documento_id: 'doc-1' })

    await expect(uploadTextDocument('Texto sintético.')).resolves.toEqual({
      documento_id: 'doc-1',
    })

    expect(apiRequestMock).toHaveBeenCalledWith(
      '/api/documents/text',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: 'Texto sintético.' }),
      },
      {
        allowedDetails: [
          'invalid_request',
          'text_too_long',
          'anonymization_not_configured',
          'duplicate_document',
          'limit_exceeded',
          'document_failed',
        ],
      },
    )
  })
})

describe('uploadDocument', () => {
  const FILE = new File(['%PDF-1.4'], 'informe-sintetico.pdf', {
    type: 'application/pdf',
  })

  it('envía el fichero como multipart a /api/documents', async () => {
    apiRequestMock.mockResolvedValue({ documento_id: 'doc-2' })

    await expect(uploadDocument(FILE)).resolves.toEqual({
      documento_id: 'doc-2',
    })

    expect(apiRequestMock).toHaveBeenCalledTimes(1)
    const [path, init, options] = apiRequestMock.mock.calls[0]
    expect(path).toBe('/api/documents')
    expect(init.method).toBe('POST')
    expect(init.headers).toBeUndefined()
    expect(init.body).toBeInstanceOf(FormData)
    expect((init.body as FormData).get('file')).toBe(FILE)
    expect(options.allowedDetails).toEqual([
      'invalid_request',
      'file_too_large',
      'unsupported_format',
      'text_too_long',
      'extraction_not_configured',
      'anonymization_not_configured',
      'duplicate_document',
      'limit_exceeded',
      'document_failed',
    ])
  })

  it('distingue el alta guardada del resultado retenido o ilegible', () => {
    const outcome = {
      status: 'ilegible' as const,
      confidence: null,
      anonymized_text: null,
      entities_count: {},
      reason: 'texto_vacio',
    }
    expect(esDocumentoGuardado({ documento_id: 'doc-1' })).toBe(true)
    expect(esDocumentoGuardado(outcome)).toBe(false)
  })
})

describe('lectura, marca y validación', () => {
  it('lista los documentos y devuelve la lista de la respuesta', async () => {
    const documentos: DocumentoListado[] = [
      {
        documento_id: '03600000-0000-4000-8000-000000000001',
        nombre: 'Documento · 17 dic 2026',
        estado_anon: 'validado',
        posiciones_validas: true,
        creado_en: '2026-12-17T10:00:00',
      },
    ]
    apiRequestMock.mockResolvedValue({ documentos })

    await expect(listarDocumentos()).resolves.toEqual(documentos)

    expect(apiRequestMock).toHaveBeenCalledWith(
      '/api/documents',
      { method: 'GET' },
      { allowedDetails: ['invalid_request', 'document_failed'] },
    )
  })

  it('convierte el error del listado en DocumentsError', async () => {
    apiRequestMock.mockRejectedValueOnce(new ApiError(500, 'document_failed'))

    const error = await listarDocumentos().catch((reason) => reason)
    expect(error).toBeInstanceOf(DocumentsError)
    expect(error.detail).toBe('document_failed')
  })

  it('lee el documento por su UUID codificado', async () => {
    apiRequestMock.mockResolvedValue(DOCUMENT)

    await expect(getDocument('un/uuid')).resolves.toEqual(DOCUMENT)

    expect(apiRequestMock).toHaveBeenCalledWith(
      '/api/documents/un%2Fuuid',
      { method: 'GET' },
      {
        allowedDetails: [
          'invalid_request',
          'document_not_found',
          'document_failed',
        ],
      },
    )
  })

  it('marca un tramo con inicio y fin en puntos de código', async () => {
    apiRequestMock.mockResolvedValue(DOCUMENT)

    await expect(markDocument('doc-1', 3, 7)).resolves.toEqual(DOCUMENT)

    expect(apiRequestMock).toHaveBeenCalledWith(
      '/api/documents/doc-1/marks',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ inicio: 3, fin: 7 }),
      },
      {
        allowedDetails: [
          'invalid_request',
          'document_not_found',
          'document_not_pending',
          'document_invalid',
          'invalid_range',
          'document_failed',
        ],
      },
    )
  })

  it('valida el documento', async () => {
    apiRequestMock.mockResolvedValue({
      ...DOCUMENT,
      estado_anon: 'validado',
    })

    await expect(validateDocument('doc-1')).resolves.toMatchObject({
      estado_anon: 'validado',
    })

    expect(apiRequestMock).toHaveBeenCalledWith(
      '/api/documents/doc-1/validate',
      { method: 'POST' },
      {
        allowedDetails: [
          'invalid_request',
          'document_not_found',
          'document_not_pending',
          'document_invalid',
          'document_failed',
        ],
      },
    )
  })

  it.each([
    [uploadTextDocument, 'texto sintético'],
    [getDocument, 'doc-1'],
    [validateDocument, 'doc-1'],
  ] as const)(
    'convierte ApiError en DocumentsError y conserva SessionExpiredError',
    async (call, argument) => {
      apiRequestMock.mockRejectedValueOnce(new ApiError(409, 'limit_exceeded'))
      const error = await call(argument).catch((reason) => reason)
      expect(error).toBeInstanceOf(DocumentsError)
      expect(error.detail).toBe('limit_exceeded')

      apiRequestMock.mockRejectedValueOnce(new SessionExpiredError())
      await expect(call(argument)).rejects.toBeInstanceOf(SessionExpiredError)
    },
  )

  it('propaga cualquier otro error', async () => {
    const failure = new Error('fallo inesperado')
    apiRequestMock.mockRejectedValue(failure)

    await expect(markDocument('doc-1', 0, 1)).rejects.toBe(failure)
  })
})
