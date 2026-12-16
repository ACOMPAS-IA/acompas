import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import {
  AnonymizationError,
  type AnonymizationResult,
  type AnonymizeFile,
  type AnonymizeText,
} from '../api/anonymization.ts'
import { SessionExpiredError } from '../api/client.ts'
import { UploadPage } from './UploadPage.tsx'

// Textos breves e inventados, con etiquetas de anonimización (ACO-032, sección 9).
const TEXT = 'Informe inventado de [PACIENTE]. Firma [SANITARIO_1].'
const VALID: AnonymizationResult = {
  status: 'validado',
  confidence: 0.93,
  anonymized_text: TEXT,
  entities_count: { PERSON: 1 },
  reason: null,
}
const ILLEGIBLE: AnonymizationResult = {
  status: 'ilegible',
  confidence: null,
  anonymized_text: null,
  entities_count: {},
  reason: 'texto_vacio',
}
const LOW_CONFIDENCE: AnonymizationResult = {
  ...ILLEGIBLE,
  reason: 'baja_confianza_ocr',
}

const LABEL = 'Documento (.txt, .pdf, .jpg o .png)'
const FORMAT_ERROR =
  'El formato del documento no es compatible. Usa un PDF, un JPG o un PNG.'
const LOCAL_FORMAT_ERROR =
  'El formato del documento no es compatible. Usa un TXT, un PDF, un JPG o un PNG.'

afterEach(cleanup)

function uploadButton() {
  return screen.getByRole('button', { name: 'Subir y anonimizar' })
}

function selectFiles(files: File[]) {
  fireEvent.change(screen.getByLabelText(LABEL), {
    target: { files },
  })
}

function selectFile(file: File) {
  selectFiles([file])
}

async function submit() {
  await act(async () => {
    fireEvent.click(uploadButton())
  })
}

function txt(contents: string | ArrayBuffer, name = 'documento-sintetico.txt') {
  return new File([contents], name, { type: 'text/plain' })
}

function binary(
  name = 'documento-sintetico.pdf',
  type = 'application/pdf',
  size = 4,
) {
  return new File([new Uint8Array(size)], name, { type })
}

describe('UploadPage', () => {
  it('muestra el selector con los cinco formatos y el botón deshabilitado sin fichero', () => {
    const { container } = render(
      <UploadPage onResult={vi.fn()} anonymize={vi.fn()} anonymizeFile={vi.fn()} />,
    )

    expect(screen.getByRole('heading', { name: 'Subir documento' })).toBeDefined()
    const input = screen.getByLabelText(LABEL) as HTMLInputElement
    expect(input.type).toBe('file')
    for (const extension of ['.txt', '.pdf', '.jpg', '.jpeg', '.png']) {
      expect(input.accept).toContain(extension)
    }
    expect(input.multiple).toBe(false)
    expect(uploadButton().hasAttribute('disabled')).toBe(true)
    expect(container.querySelector('main, header, nav, footer')).toBeNull()
  })

  it('rechaza una extensión no admitida con un aviso local y sin llamar al API', async () => {
    const anonymize = vi.fn<AnonymizeText>()
    const anonymizeFile = vi.fn<AnonymizeFile>()
    render(
      <UploadPage
        onResult={vi.fn()}
        anonymize={anonymize}
        anonymizeFile={anonymizeFile}
      />,
    )

    selectFile(new File(['contenido'], 'documento.docx'))
    await submit()

    expect((await screen.findByRole('alert')).textContent).toBe(
      LOCAL_FORMAT_ERROR,
    )
    expect(anonymize).not.toHaveBeenCalled()
    expect(anonymizeFile).not.toHaveBeenCalled()
  })

  it('rechaza un .txt de más de 128 KiB sin leerlo ni llamar al API', async () => {
    const anonymize = vi.fn<AnonymizeText>()
    const anonymizeFile = vi.fn<AnonymizeFile>()
    render(
      <UploadPage
        onResult={vi.fn()}
        anonymize={anonymize}
        anonymizeFile={anonymizeFile}
      />,
    )

    selectFile(txt(new Uint8Array(128 * 1024 + 1).buffer, 'grande.txt'))
    await submit()

    expect((await screen.findByRole('alert')).textContent).toBe(
      'El documento supera el máximo de 30 000 caracteres.',
    )
    expect(anonymize).not.toHaveBeenCalled()
    expect(anonymizeFile).not.toHaveBeenCalled()
  })

  it('rechaza un texto de más de 30 000 caracteres y acepta exactamente 30 000', async () => {
    const anonymize = vi.fn<AnonymizeText>(async () => VALID)
    const onResult = vi.fn()
    render(<UploadPage onResult={onResult} anonymize={anonymize} />)

    selectFile(txt('a'.repeat(30_001), 'largo.txt'))
    await submit()

    expect((await screen.findByRole('alert')).textContent).toBe(
      'El documento supera el máximo de 30 000 caracteres.',
    )
    expect(anonymize).not.toHaveBeenCalled()

    cleanup()
    render(<UploadPage onResult={onResult} anonymize={anonymize} />)
    selectFile(txt('a'.repeat(30_000), 'justo.txt'))
    await submit()

    await waitFor(() =>
      expect(anonymize).toHaveBeenCalledWith('a'.repeat(30_000)),
    )
    expect(onResult).toHaveBeenCalledWith(VALID)
  })

  it('rechaza un .txt que no es UTF-8 válido sin llamar al API', async () => {
    const anonymize = vi.fn<AnonymizeText>()
    render(<UploadPage onResult={vi.fn()} anonymize={anonymize} />)

    selectFile(txt(new Uint8Array([0xff, 0xfe]).buffer, 'invalido.txt'))
    await submit()

    expect((await screen.findByRole('alert')).textContent).toBe(
      'El fichero no está codificado en UTF-8.',
    )
    expect(anonymize).not.toHaveBeenCalled()
  })

  it('lee un .txt válido, llama a la anonimización y entrega el resultado', async () => {
    const anonymize = vi.fn<AnonymizeText>(async () => VALID)
    const anonymizeFile = vi.fn<AnonymizeFile>()
    const onResult = vi.fn()
    render(
      <UploadPage
        onResult={onResult}
        anonymize={anonymize}
        anonymizeFile={anonymizeFile}
      />,
    )

    selectFile(txt(TEXT))
    await submit()

    await waitFor(() => expect(anonymize).toHaveBeenCalledWith(TEXT))
    expect(anonymizeFile).not.toHaveBeenCalled()
    expect(onResult).toHaveBeenCalledWith(VALID)
  })

  it('envía un .txt vacío para que el servidor devuelva ilegible', async () => {
    const anonymize = vi.fn<AnonymizeText>(async () => ILLEGIBLE)
    const onResult = vi.fn()
    render(<UploadPage onResult={onResult} anonymize={anonymize} />)

    selectFile(txt('', 'vacio.txt'))
    await submit()

    await waitFor(() => expect(anonymize).toHaveBeenCalledWith(''))
    expect(onResult).toHaveBeenCalledWith(ILLEGIBLE)
  })

  it.each([
    ['.pdf', 'application/pdf'],
    ['.jpg', 'image/jpeg'],
    ['.jpeg', 'image/jpeg'],
    ['.png', 'image/png'],
  ])('envía %s al endpoint de fichero sin leerlo', async (extension, type) => {
    const anonymize = vi.fn<AnonymizeText>()
    const file = binary(`documento-sintetico${extension}`, type)
    const anonymizeFile = vi.fn<AnonymizeFile>(async () => VALID)
    const onResult = vi.fn()
    render(
      <UploadPage
        onResult={onResult}
        anonymize={anonymize}
        anonymizeFile={anonymizeFile}
      />,
    )

    selectFile(file)
    await submit()

    await waitFor(() => expect(anonymizeFile).toHaveBeenCalledWith(file))
    expect(anonymize).not.toHaveBeenCalled()
    expect(onResult).toHaveBeenCalledWith(VALID)
    expect(screen.queryByText(file.name)).toBeNull()
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('acepta 20 000 000 bytes y rechaza 20 000 001 sin llamar al API', async () => {
    const anonymizeFile = vi.fn<AnonymizeFile>(async () => VALID)
    render(<UploadPage onResult={vi.fn()} anonymizeFile={anonymizeFile} />)

    const exact = binary('exacto.pdf', 'application/pdf', 20_000_000)
    selectFile(exact)
    await submit()

    await waitFor(() => expect(anonymizeFile).toHaveBeenCalledWith(exact))

    cleanup()
    anonymizeFile.mockClear()
    render(<UploadPage onResult={vi.fn()} anonymizeFile={anonymizeFile} />)

    selectFile(binary('grande.pdf', 'application/pdf', 20_000_001))
    await submit()

    expect((await screen.findByRole('alert')).textContent).toBe(
      'El documento supera el máximo de 20 MB.',
    )
    expect(anonymizeFile).not.toHaveBeenCalled()
  })

  it('solo usa el primer fichero cuando el navegador entrega varios', async () => {
    const first = binary('primero.pdf')
    const second = binary('segundo.pdf')
    const anonymizeFile = vi.fn<AnonymizeFile>(async () => VALID)
    render(<UploadPage onResult={vi.fn()} anonymizeFile={anonymizeFile} />)

    selectFiles([first, second])
    await submit()

    await waitFor(() => expect(anonymizeFile).toHaveBeenCalledWith(first))
    expect(anonymizeFile).toHaveBeenCalledTimes(1)
  })

  it('entrega el ilegible de baja confianza sin distinguirlo', async () => {
    const anonymizeFile = vi.fn<AnonymizeFile>(async () => LOW_CONFIDENCE)
    const onResult = vi.fn()
    render(<UploadPage onResult={onResult} anonymizeFile={anonymizeFile} />)

    selectFile(binary('escaneado.pdf'))
    await submit()

    await waitFor(() => expect(onResult).toHaveBeenCalledWith(LOW_CONFIDENCE))
    expect(screen.queryByRole('alert')).toBeNull()
  })

  const ERRORS: Array<[string, string]> = [
    ['file_too_large', 'El documento supera el máximo de 20 MB.'],
    ['unsupported_format', FORMAT_ERROR],
    ['text_too_long', 'El documento supera el máximo de 30 000 caracteres.'],
    [
      'invalid_request',
      'No se ha podido procesar la petición. Inténtalo de nuevo.',
    ],
    [
      'extraction_not_configured',
      'El servicio de extracción no está disponible. Avisa al equipo.',
    ],
    [
      'anonymization_not_configured',
      'El servicio de anonimización no está disponible. Avisa al equipo.',
    ],
    [
      'anonymization_failed',
      'No se ha podido anonimizar el documento. Inténtalo de nuevo.',
    ],
    ['forbidden', 'No tienes permiso para subir documentos.'],
    [
      'auth_unavailable',
      'El servicio de autenticación no está disponible. Inténtalo de nuevo.',
    ],
    [
      'request_failed',
      'No se ha podido anonimizar el documento. Inténtalo de nuevo.',
    ],
  ]

  it.each(ERRORS)('muestra el mensaje de %s', async (detail, message) => {
    const anonymize = vi.fn<AnonymizeText>(async () => {
      throw new AnonymizationError(detail)
    })
    render(<UploadPage onResult={vi.fn()} anonymize={anonymize} />)

    selectFile(txt(TEXT))
    await submit()

    expect((await screen.findByRole('alert')).textContent).toBe(message)
  })

  it('muestra el mensaje de un error del endpoint de fichero', async () => {
    const anonymizeFile = vi.fn<AnonymizeFile>(async () => {
      throw new AnonymizationError('unsupported_format')
    })
    render(<UploadPage onResult={vi.fn()} anonymizeFile={anonymizeFile} />)

    selectFile(binary('renombrado.pdf'))
    await submit()

    expect((await screen.findByRole('alert')).textContent).toBe(FORMAT_ERROR)
    expect(anonymizeFile).toHaveBeenCalledTimes(1)
  })

  it('reintenta con el mismo fichero y muestra el estado de espera', async () => {
    let resolve!: (value: AnonymizationResult) => void
    const anonymize = vi
      .fn<AnonymizeText>()
      .mockRejectedValueOnce(new AnonymizationError('request_failed'))
      .mockImplementationOnce(
        () => new Promise<AnonymizationResult>((done) => (resolve = done)),
      )
    const onResult = vi.fn()
    render(<UploadPage onResult={onResult} anonymize={anonymize} />)

    selectFile(txt(TEXT))
    await submit()
    await screen.findByRole('alert')

    const retry = screen.getByRole('button', { name: 'Reintentar' })
    expect(retry.hasAttribute('disabled')).toBe(false)

    await act(async () => {
      fireEvent.click(retry)
    })

    expect(screen.getByRole('status').textContent).toContain(
      'Subiendo y anonimizando',
    )
    expect(
      screen.getByRole('button', { name: 'Procesando…' }).hasAttribute('disabled'),
    ).toBe(true)

    await act(async () => {
      resolve(VALID)
    })

    expect(anonymize).toHaveBeenCalledTimes(2)
    expect(anonymize.mock.calls[0][0]).toBe(TEXT)
    expect(anonymize.mock.calls[1][0]).toBe(TEXT)
    expect(onResult).toHaveBeenCalledWith(VALID)
  })

  it('no muestra un error local si la sesión ha caducado', async () => {
    const anonymize = vi.fn<AnonymizeText>(async () => {
      throw new SessionExpiredError()
    })
    const onResult = vi.fn()
    render(<UploadPage onResult={onResult} anonymize={anonymize} />)

    selectFile(txt(TEXT))
    await submit()

    await waitFor(() =>
      expect(
        screen
          .getByRole('button', { name: 'Subir y anonimizar' })
          .hasAttribute('disabled'),
      ).toBe(false),
    )
    expect(screen.queryByRole('alert')).toBeNull()
    expect(onResult).not.toHaveBeenCalled()
  })

  it('no expone el nombre del fichero ni el texto original', async () => {
    const anonymize = vi.fn<AnonymizeText>(async () => VALID)
    render(<UploadPage onResult={vi.fn()} anonymize={anonymize} />)

    selectFile(txt(TEXT, 'documento-sintetico.txt'))
    expect(screen.queryByText('documento-sintetico.txt')).toBeNull()

    await submit()

    await waitFor(() => expect(anonymize).toHaveBeenCalled())
    expect(screen.queryByText('documento-sintetico.txt')).toBeNull()
    expect(screen.queryByText(TEXT)).toBeNull()
  })
})
