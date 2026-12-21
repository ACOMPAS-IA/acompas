import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import {
  AnonymizationError,
  type AnonymizationResult,
} from '../api/anonymization.ts'
import { SessionExpiredError } from '../api/client.ts'
import {
  DocumentsError,
  type AltaDocumento,
} from '../api/documents.ts'
import { UploadPage } from './UploadPage.tsx'

type UploadText = (text: string) => Promise<AltaDocumento>
type UploadFile = (file: File) => Promise<AltaDocumento>

// Textos breves e inventados, con etiquetas de anonimización (ACO-032, sección 9).
const TEXT = 'Informe inventado de [PACIENTE]. Firma [SANITARIO_1].'
const VALID = { documento_id: 'doc-sintetico' } as const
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
      <UploadPage onResult={vi.fn()} uploadText={vi.fn()} uploadFile={vi.fn()} />,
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
    const uploadText = vi.fn<UploadText>()
    const uploadFile = vi.fn<UploadFile>()
    render(
      <UploadPage
        onResult={vi.fn()}
        uploadText={uploadText}
        uploadFile={uploadFile}
      />,
    )

    selectFile(new File(['contenido'], 'documento.docx'))
    await submit()

    expect((await screen.findByRole('alert')).textContent).toBe(
      LOCAL_FORMAT_ERROR,
    )
    expect(uploadText).not.toHaveBeenCalled()
    expect(uploadFile).not.toHaveBeenCalled()
  })

  it('rechaza un .txt de más de 128 KiB sin leerlo ni llamar al API', async () => {
    const uploadText = vi.fn<UploadText>()
    const uploadFile = vi.fn<UploadFile>()
    render(
      <UploadPage
        onResult={vi.fn()}
        uploadText={uploadText}
        uploadFile={uploadFile}
      />,
    )

    selectFile(txt(new Uint8Array(128 * 1024 + 1).buffer, 'grande.txt'))
    await submit()

    expect((await screen.findByRole('alert')).textContent).toBe(
      'El documento supera el máximo de 30 000 caracteres.',
    )
    expect(uploadText).not.toHaveBeenCalled()
    expect(uploadFile).not.toHaveBeenCalled()
  })

  it('rechaza un texto de más de 30 000 caracteres y acepta exactamente 30 000', async () => {
    const uploadText = vi.fn<UploadText>(async () => VALID)
    const onResult = vi.fn()
    render(<UploadPage onResult={onResult} uploadText={uploadText} />)

    selectFile(txt('a'.repeat(30_001), 'largo.txt'))
    await submit()

    expect((await screen.findByRole('alert')).textContent).toBe(
      'El documento supera el máximo de 30 000 caracteres.',
    )
    expect(uploadText).not.toHaveBeenCalled()

    cleanup()
    render(<UploadPage onResult={onResult} uploadText={uploadText} />)
    selectFile(txt('a'.repeat(30_000), 'justo.txt'))
    await submit()

    await waitFor(() =>
      expect(uploadText).toHaveBeenCalledWith('a'.repeat(30_000)),
    )
    expect(onResult).toHaveBeenCalledWith(VALID)
  })

  it('rechaza un .txt que no es UTF-8 válido sin llamar al API', async () => {
    const uploadText = vi.fn<UploadText>()
    render(<UploadPage onResult={vi.fn()} uploadText={uploadText} />)

    selectFile(txt(new Uint8Array([0xff, 0xfe]).buffer, 'invalido.txt'))
    await submit()

    expect((await screen.findByRole('alert')).textContent).toBe(
      'El fichero no está codificado en UTF-8.',
    )
    expect(uploadText).not.toHaveBeenCalled()
  })

  it('lee un .txt válido, llama a la anonimización y entrega el resultado', async () => {
    const uploadText = vi.fn<UploadText>(async () => VALID)
    const uploadFile = vi.fn<UploadFile>()
    const onResult = vi.fn()
    render(
      <UploadPage
        onResult={onResult}
        uploadText={uploadText}
        uploadFile={uploadFile}
      />,
    )

    selectFile(txt(TEXT))
    await submit()

    await waitFor(() => expect(uploadText).toHaveBeenCalledWith(TEXT))
    expect(uploadFile).not.toHaveBeenCalled()
    expect(onResult).toHaveBeenCalledWith(VALID)
  })

  it('envía un .txt vacío para que el servidor devuelva ilegible', async () => {
    const uploadText = vi.fn<UploadText>(async () => ILLEGIBLE)
    const onResult = vi.fn()
    render(<UploadPage onResult={onResult} uploadText={uploadText} />)

    selectFile(txt('', 'vacio.txt'))
    await submit()

    await waitFor(() => expect(uploadText).toHaveBeenCalledWith(''))
    expect(onResult).toHaveBeenCalledWith(ILLEGIBLE)
  })

  it.each([
    ['.pdf', 'application/pdf'],
    ['.jpg', 'image/jpeg'],
    ['.jpeg', 'image/jpeg'],
    ['.png', 'image/png'],
  ])('envía %s al endpoint de fichero sin leerlo', async (extension, type) => {
    const uploadText = vi.fn<UploadText>()
    const file = binary(`documento-sintetico${extension}`, type)
    const uploadFile = vi.fn<UploadFile>(async () => VALID)
    const onResult = vi.fn()
    render(
      <UploadPage
        onResult={onResult}
        uploadText={uploadText}
        uploadFile={uploadFile}
      />,
    )

    selectFile(file)
    await submit()

    await waitFor(() => expect(uploadFile).toHaveBeenCalledWith(file))
    expect(uploadText).not.toHaveBeenCalled()
    expect(onResult).toHaveBeenCalledWith(VALID)
    expect(screen.queryByText(file.name)).toBeNull()
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('acepta 20 000 000 bytes y rechaza 20 000 001 sin llamar al API', async () => {
    const uploadFile = vi.fn<UploadFile>(async () => VALID)
    render(<UploadPage onResult={vi.fn()} uploadFile={uploadFile} />)

    const exact = binary('exacto.pdf', 'application/pdf', 20_000_000)
    selectFile(exact)
    await submit()

    await waitFor(() => expect(uploadFile).toHaveBeenCalledWith(exact))

    cleanup()
    uploadFile.mockClear()
    render(<UploadPage onResult={vi.fn()} uploadFile={uploadFile} />)

    selectFile(binary('grande.pdf', 'application/pdf', 20_000_001))
    await submit()

    expect((await screen.findByRole('alert')).textContent).toBe(
      'El documento supera el máximo de 20 MB.',
    )
    expect(uploadFile).not.toHaveBeenCalled()
  })

  it('solo usa el primer fichero cuando el navegador entrega varios', async () => {
    const first = binary('primero.pdf')
    const second = binary('segundo.pdf')
    const uploadFile = vi.fn<UploadFile>(async () => VALID)
    render(<UploadPage onResult={vi.fn()} uploadFile={uploadFile} />)

    selectFiles([first, second])
    await submit()

    await waitFor(() => expect(uploadFile).toHaveBeenCalledWith(first))
    expect(uploadFile).toHaveBeenCalledTimes(1)
  })

  it('entrega el ilegible de baja confianza sin distinguirlo', async () => {
    const uploadFile = vi.fn<UploadFile>(async () => LOW_CONFIDENCE)
    const onResult = vi.fn()
    render(<UploadPage onResult={onResult} uploadFile={uploadFile} />)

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
    const uploadText = vi.fn<UploadText>(async () => {
      throw new DocumentsError(detail)
    })
    render(<UploadPage onResult={vi.fn()} uploadText={uploadText} />)

    selectFile(txt(TEXT))
    await submit()

    expect((await screen.findByRole('alert')).textContent).toBe(message)
  })

  it('muestra el mensaje de un error del endpoint de fichero', async () => {
    const uploadFile = vi.fn<UploadFile>(async () => {
      throw new AnonymizationError('unsupported_format')
    })
    render(<UploadPage onResult={vi.fn()} uploadFile={uploadFile} />)

    selectFile(binary('renombrado.pdf'))
    await submit()

    expect((await screen.findByRole('alert')).textContent).toBe(FORMAT_ERROR)
    expect(uploadFile).toHaveBeenCalledTimes(1)
  })

  it('reintenta con el mismo fichero y muestra el estado de espera', async () => {
    let resolve!: (value: AltaDocumento) => void
    const uploadText = vi
      .fn<UploadText>()
      .mockRejectedValueOnce(new DocumentsError('request_failed'))
      .mockImplementationOnce(
        () => new Promise<AltaDocumento>((done) => (resolve = done)),
      )
    const onResult = vi.fn()
    render(<UploadPage onResult={onResult} uploadText={uploadText} />)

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

    expect(uploadText).toHaveBeenCalledTimes(2)
    expect(uploadText.mock.calls[0][0]).toBe(TEXT)
    expect(uploadText.mock.calls[1][0]).toBe(TEXT)
    expect(onResult).toHaveBeenCalledWith(VALID)
  })

  it('no muestra un error local si la sesión ha caducado', async () => {
    const uploadText = vi.fn<UploadText>(async () => {
      throw new SessionExpiredError()
    })
    const onResult = vi.fn()
    render(<UploadPage onResult={onResult} uploadText={uploadText} />)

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
    const uploadText = vi.fn<UploadText>(async () => VALID)
    render(<UploadPage onResult={vi.fn()} uploadText={uploadText} />)

    selectFile(txt(TEXT, 'documento-sintetico.txt'))
    expect(screen.queryByText('documento-sintetico.txt')).toBeNull()

    await submit()

    await waitFor(() => expect(uploadText).toHaveBeenCalled())
    expect(screen.queryByText('documento-sintetico.txt')).toBeNull()
    expect(screen.queryByText(TEXT)).toBeNull()
  })

  it('ofrece abrir la conversación sin subir nada (ACO-044, P8)', () => {
    const onOpenConversation = vi.fn()
    const uploadText = vi.fn()
    const uploadFile = vi.fn()
    render(
      <UploadPage
        onResult={vi.fn()}
        onOpenConversation={onOpenConversation}
        uploadText={uploadText}
        uploadFile={uploadFile}
      />,
    )

    const link = screen.getByRole('button', { name: 'Conversar con mis documentos' })
    expect(link.getAttribute('type')).toBe('button')
    fireEvent.click(link)

    expect(onOpenConversation).toHaveBeenCalledTimes(1)
    expect(uploadText).not.toHaveBeenCalled()
    expect(uploadFile).not.toHaveBeenCalled()
  })

  it('deshabilita el enlace a la conversación mientras se sube un documento', async () => {
    let resolve!: (value: AltaDocumento) => void
    const uploadText = vi
      .fn<UploadText>()
      .mockImplementationOnce(
        () => new Promise<AltaDocumento>((done) => (resolve = done)),
      )
    const onResult = vi.fn()
    const onOpenConversation = vi.fn()
    render(
      <UploadPage
        onResult={onResult}
        onOpenConversation={onOpenConversation}
        uploadText={uploadText}
      />,
    )
    const link = () =>
      screen.getByRole('button', { name: 'Conversar con mis documentos' })
    expect(link().hasAttribute('disabled')).toBe(false)

    selectFile(txt(TEXT))
    await submit()

    expect(screen.getByRole('status').textContent).toContain(
      'Subiendo y anonimizando',
    )
    expect(link().hasAttribute('disabled')).toBe(true)
    fireEvent.click(link())
    expect(onOpenConversation).not.toHaveBeenCalled()

    await act(async () => {
      resolve(VALID)
    })

    expect(onResult).toHaveBeenCalledWith(VALID)
    expect(link().hasAttribute('disabled')).toBe(false)
    fireEvent.click(link())
    expect(onOpenConversation).toHaveBeenCalledTimes(1)
  })

  it('no muestra el enlace a la conversación si no se le pasa la acción', () => {
    render(<UploadPage onResult={vi.fn()} uploadText={vi.fn()} uploadFile={vi.fn()} />)

    expect(
      screen.queryByRole('button', { name: 'Conversar con mis documentos' }),
    ).toBeNull()
  })
})
