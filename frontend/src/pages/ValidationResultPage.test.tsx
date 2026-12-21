import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi, type Mock } from 'vitest'
import type { AnonymizationResult } from '../api/anonymization.ts'
import {
  DocumentsError,
  type DocumentoResponse,
} from '../api/documents.ts'
import {
  MAX_CONVERSATION_DOCUMENT_CHARS,
  ValidationResultPage,
  canOpenConversation,
  canOpenValidatedDocument,
  replacedDataLabels,
} from './ValidationResultPage.tsx'

// Texto inventado con etiquetas de anonimización (ACO-032, sección 9).
const ANONYMIZED = 'Paciente: [PACIENTE]. DNI: [DNI].'
const ORIGINAL = 'Paciente: Juan Pérez. DNI: 12345678Z.'

const CONTINUE_LABEL = 'Continuar a la conversación'

const REPLACED_LEAD = 'Hemos sustituido los datos que te identifican:'
const NOTHING_REPLACED = 'No se han detectado datos que te identifiquen.'

const LABEL_NOTICE =
  'Los corchetes son una ayuda para leer el texto. Pueden no acertar con el papel de la persona: [PERSONA_1] puede ser un médico o un familiar. Lo importante es que el dato que te identifica ya no está, aunque la etiqueta no acierte con el rol.'
const OVER_NOTICE =
  'También puede pasar lo contrario: que hayamos sustituido un dato que te ayudaba a entender el informe, como una fecha. Es deliberado. Ante la duda, preferimos quitar el dato a dejar escapar algo que te identifique.'

const TOO_LONG_TEXT =
  'El documento es demasiado largo una vez anonimizado y no se puede usar en la conversación. Prueba con un documento más corto.'

const MAX_TEXT = 'a'.repeat(MAX_CONVERSATION_DOCUMENT_CHARS)
const OVER_LIMIT_TEXT = 'a'.repeat(MAX_CONVERSATION_DOCUMENT_CHARS + 1)
const MAX_EMOJIS = '😀'.repeat(MAX_CONVERSATION_DOCUMENT_CHARS)

const VALID: AnonymizationResult = {
  status: 'validado',
  confidence: 0.93,
  anonymized_text: ANONYMIZED,
  entities_count: { PERSON: 2, ES_DNI: 1 },
  reason: null,
}

const RETAINED: AnonymizationResult = {
  status: 'retenido',
  confidence: 0.42,
  anonymized_text: null,
  entities_count: { PERSON: 1 },
  reason: 'baja_confianza',
}

const ILLEGIBLE: AnonymizationResult = {
  status: 'ilegible',
  confidence: 1,
  anonymized_text: null,
  entities_count: {},
  reason: 'texto_vacio',
}

afterEach(cleanup)

function renderPage(result: AnonymizationResult) {
  const onContinue = vi.fn()
  const onRestart = vi.fn()
  const view = render(
    <ValidationResultPage
      result={result}
      onContinue={onContinue}
      onRestart={onRestart}
    />,
  )
  return { ...view, onContinue, onRestart }
}

function replacedItems(): (string | null)[] {
  return screen.getAllByRole('listitem').map((item) => item.textContent)
}

function normalizeWhitespace(text: string): string {
  return text.replace(/\s+/g, ' ').trim()
}

describe('ValidationResultPage', () => {
  it('muestra los datos sustituidos en lenguaje natural y el texto anonimizado', () => {
    const { container, onContinue } = renderPage(VALID)

    expect(screen.getByRole('heading', { name: 'Documento validado' })).toBeDefined()
    expect(screen.getByText(REPLACED_LEAD)).toBeDefined()
    // Orden por importancia, no alfabético por el código interno.
    expect(replacedItems()).toEqual(['tu DNI', 'nombres de personas'])
    expect(screen.getByText(ANONYMIZED)).toBeDefined()

    const anonymized = container.querySelector('.result__anonymized')
    expect(anonymized?.tagName).toBe('PRE')

    fireEvent.click(screen.getByRole('button', { name: CONTINUE_LABEL }))
    expect(onContinue).toHaveBeenCalledTimes(1)
    expect(screen.queryByRole('button', { name: 'Probar con otro documento' })).toBeNull()
    expect(container.querySelector('main, header, nav, footer')).toBeNull()
  })

  it('no muestra la confianza ni los tipos internos en ningún sitio', () => {
    const { container } = renderPage(VALID)

    expect(screen.queryByText(/Confianza/)).toBeNull()
    expect(screen.queryByText(/Entidades detectadas/)).toBeNull()
    expect(screen.queryByText(/ES_DNI|DATE_TIME|PERSONAL_SANITARIO/)).toBeNull()
    // Tampoco escondidos tras un desplegable.
    expect(container.querySelector('details')).toBeNull()
  })

  it('da los dos avisos con el texto completo de P8', () => {
    const { container } = renderPage(VALID)

    const notices = Array.from(
      container.querySelectorAll('.result__notice'),
    ).map((notice) => normalizeWhitespace(notice.textContent ?? ''))

    expect(notices).toEqual([
      normalizeWhitespace(LABEL_NOTICE),
      normalizeWhitespace(OVER_NOTICE),
    ])
  })

  it('avisa cuando no se ha sustituido ningún dato', () => {
    renderPage({ ...VALID, entities_count: {} })

    expect(screen.getByText(NOTHING_REPLACED)).toBeDefined()
    expect(screen.queryByText(REPLACED_LEAD)).toBeNull()
    expect(screen.queryByRole('listitem')).toBeNull()
    expect(
      screen.getByRole('button', { name: CONTINUE_LABEL }),
    ).toBeDefined()
  })

  it('agrupa un tipo desconocido como otros datos identificativos', () => {
    renderPage({
      ...VALID,
      entities_count: { ES_DNI: 1, TIPO_NUEVO: 2 },
    })

    expect(replacedItems()).toEqual(['tu DNI', 'otros datos identificativos'])
  })

  it('ofrece continuar con 30 000 puntos de código', () => {
    renderPage({ ...VALID, anonymized_text: MAX_TEXT })

    expect(screen.getByRole('button', { name: CONTINUE_LABEL })).toBeDefined()
    expect(screen.queryByText(TOO_LONG_TEXT)).toBeNull()
    expect(
      screen.queryByRole('button', { name: 'Probar con otro documento' }),
    ).toBeNull()
  })

  it('avisa y ofrece volver a subir con 30 001 puntos de código', () => {
    const { container, onRestart } = renderPage({
      ...VALID,
      anonymized_text: OVER_LIMIT_TEXT,
    })

    expect(screen.getByText(TOO_LONG_TEXT)).toBeDefined()
    expect(screen.queryByRole('button', { name: CONTINUE_LABEL })).toBeNull()

    fireEvent.click(
      screen.getByRole('button', { name: 'Probar con otro documento' }),
    )
    expect(onRestart).toHaveBeenCalledTimes(1)

    // El resto del resultado sigue visible (ACO-032, sección 8.4).
    expect(
      screen.getByRole('heading', { name: 'Documento validado' }),
    ).toBeDefined()
    expect(replacedItems()).toEqual(['tu DNI', 'nombres de personas'])
    expect(
      container.querySelector('.result__anonymized')?.textContent,
    ).toBe(OVER_LIMIT_TEXT)
  })

  it('cuenta puntos de código y permite 30 000 emojis', () => {
    expect(MAX_EMOJIS.length).toBe(MAX_CONVERSATION_DOCUMENT_CHARS * 2)
    renderPage({ ...VALID, anonymized_text: MAX_EMOJIS })

    expect(screen.getByRole('button', { name: CONTINUE_LABEL })).toBeDefined()
    expect(screen.queryByText(TOO_LONG_TEXT)).toBeNull()
  })

  it('no muestra el aviso de longitud en retenido ni en ilegible', () => {
    const { unmount } = renderPage(RETAINED)
    expect(screen.queryByText(TOO_LONG_TEXT)).toBeNull()
    unmount()

    renderPage(ILLEGIBLE)
    expect(screen.queryByText(TOO_LONG_TEXT)).toBeNull()
  })

  it('no ofrece continuar si el texto anonimizado es nulo', () => {
    renderPage({ ...VALID, anonymized_text: null })

    expect(
      screen.queryByRole('button', { name: CONTINUE_LABEL }),
    ).toBeNull()
  })

  it('muestra el aviso de retenido sin texto, datos sustituidos ni avisos', () => {
    const { onRestart } = renderPage(RETAINED)

    expect(screen.getByRole('heading', { name: 'Documento retenido' })).toBeDefined()
    expect(
      screen.getByText(
        'No se ha podido procesar el documento con garantías. Puedes intentarlo con otra copia.',
      ),
    ).toBeDefined()
    expect(screen.queryByText(/Confianza/)).toBeNull()
    expect(screen.queryByText(REPLACED_LEAD)).toBeNull()
    expect(screen.queryByText(LABEL_NOTICE)).toBeNull()
    expect(screen.queryByRole('listitem')).toBeNull()
    expect(screen.queryByText(ANONYMIZED)).toBeNull()
    expect(screen.queryByText('baja_confianza')).toBeNull()
    expect(
      screen.queryByRole('button', { name: CONTINUE_LABEL }),
    ).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'Probar con otro documento' }))
    expect(onRestart).toHaveBeenCalledTimes(1)
  })

  it('muestra el aviso de ilegible sin texto, datos sustituidos ni avisos', () => {
    const { onRestart } = renderPage(ILLEGIBLE)

    expect(screen.getByRole('heading', { name: 'Documento ilegible' })).toBeDefined()
    expect(
      screen.getByText(
        'El documento no contiene texto que se pueda leer. Puedes intentarlo con otro documento.',
      ),
    ).toBeDefined()
    expect(screen.queryByText(/Confianza/)).toBeNull()
    expect(screen.queryByText(REPLACED_LEAD)).toBeNull()
    expect(screen.queryByText(LABEL_NOTICE)).toBeNull()
    expect(screen.queryByRole('listitem')).toBeNull()
    expect(screen.queryByText('texto_vacio')).toBeNull()
    expect(
      screen.queryByRole('button', { name: CONTINUE_LABEL }),
    ).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'Probar con otro documento' }))
    expect(onRestart).toHaveBeenCalledTimes(1)
  })

  it('no muestra el texto original en ninguno de los tres estados', () => {
    const { unmount } = renderPage(VALID)
    expect(screen.queryByText(ORIGINAL)).toBeNull()
    unmount()

    renderPage(RETAINED)
    expect(screen.queryByText(ORIGINAL)).toBeNull()
    cleanup()

    renderPage(ILLEGIBLE)
    expect(screen.queryByText(ORIGINAL)).toBeNull()
  })
})

describe('replacedDataLabels', () => {
  it('traduce los tipos internos a lenguaje natural en orden de importancia', () => {
    expect(
      replacedDataLabels({
        PERSONAL_SANITARIO: 3,
        HOSPITAL: 1,
        DATE_TIME: 1,
        ES_HISTORIA_CLINICA: 1,
        PACIENTE: 1,
      }),
    ).toEqual([
      'tu nombre',
      'tu número de historia clínica',
      'tu fecha de nacimiento',
      'nombres del personal sanitario',
      'el hospital',
    ])
  })

  it('no duplica etiquetas aunque haya varios tipos con el mismo texto', () => {
    expect(replacedDataLabels({ PACIENTE: 1, PERSON: 1 })).toEqual([
      'tu nombre',
      'nombres de personas',
    ])
  })

  it('ignora los tipos con recuento cero', () => {
    expect(replacedDataLabels({ ES_DNI: 0, PERSON: 0 })).toEqual([])
  })

  it('agrupa los tipos desconocidos en una sola entrada', () => {
    expect(
      replacedDataLabels({ ES_DNI: 1, TIPO_NUEVO: 2, OTRO_TIPO: 3 }),
    ).toEqual(['tu DNI', 'otros datos identificativos'])
  })

  it('devuelve una lista vacía sin datos sustituidos', () => {
    expect(replacedDataLabels({})).toEqual([])
  })
})

describe('canOpenConversation', () => {
  it('fija el límite de conversación en 30 000 caracteres', () => {
    expect(MAX_CONVERSATION_DOCUMENT_CHARS).toBe(30_000)
  })

  it('devuelve true con 30 000 puntos de código y false con 30 001', () => {
    expect(
      canOpenConversation({ ...VALID, anonymized_text: MAX_TEXT }),
    ).toBe(true)
    expect(
      canOpenConversation({ ...VALID, anonymized_text: OVER_LIMIT_TEXT }),
    ).toBe(false)
  })
})


const DOCUMENT_ID = '03600000-0000-4000-8000-000000000001'
const DOC_TEXT = 'Paciente: [PACIENTE]. Teléfono: 600111222.'
const TEL = '600111222'
const MARCA = '[MARCA_USUARIO]'
const DOC_INVALID_TEXT =
  'El documento no se puede revisar porque su contenido ya no es válido. Para borrarlo, pide el borrado por el canal de ACANPAN.'

function documento(
  overrides: Partial<DocumentoResponse> = {},
): DocumentoResponse {
  const inicioPaciente = DOC_TEXT.indexOf('[PACIENTE]')
  return {
    documento_id: DOCUMENT_ID,
    estado_anon: 'pendiente',
    posiciones_validas: true,
    texto: DOC_TEXT,
    etiquetas: [
      {
        numero: 1,
        etiqueta: '[PACIENTE]',
        tipo_entidad: 'PACIENTE',
        fuente: 'presidio',
        confirmada: true,
        posicion_inicio: inicioPaciente,
        posicion_fin: inicioPaciente + '[PACIENTE]'.length,
      },
    ],
    ...overrides,
  }
}

type GetDocumentMock = Mock<
  (documentoId: string) => Promise<DocumentoResponse>
>
type MarkDocumentMock = Mock<
  (
    documentoId: string,
    inicio: number,
    fin: number,
  ) => Promise<DocumentoResponse>
>
type ValidateDocumentMock = Mock<
  (documentoId: string) => Promise<DocumentoResponse>
>

function renderReview(
  document: DocumentoResponse = documento(),
  mocks: {
    markDocument?: MarkDocumentMock
    validateDocument?: ValidateDocumentMock
  } = {},
) {
  const getDocument: GetDocumentMock = vi.fn(async () => document)
  const markDocument: MarkDocumentMock =
    mocks.markDocument ?? vi.fn(async () => document)
  const validateDocument: ValidateDocumentMock =
    mocks.validateDocument ??
    vi.fn(async () => documento({ estado_anon: 'validado' }))
  const onContinue = vi.fn()
  const onRestart = vi.fn()
  const onValidated = vi.fn()
  const view = render(
    <ValidationResultPage
      documentoId={DOCUMENT_ID}
      onContinue={onContinue}
      onRestart={onRestart}
      onValidated={onValidated}
      getDocument={getDocument}
      markDocument={markDocument}
      validateDocument={validateDocument}
    />,
  )
  return {
    ...view,
    getDocument,
    markDocument,
    validateDocument,
    onContinue,
    onRestart,
    onValidated,
  }
}

function selectFragment(container: HTMLElement, fragment: string) {
  const walker = document.createTreeWalker(container, NodeFilter.SHOW_TEXT)
  let node = walker.nextNode() as Text | null
  while (node) {
    const index = node.data.indexOf(fragment)
    if (index >= 0) {
      const range = document.createRange()
      range.setStart(node, index)
      range.setEnd(node, index + fragment.length)
      const selection = window.getSelection()
      selection?.removeAllRanges()
      selection?.addRange(range)
      fireEvent.mouseUp(container)
      return
    }
    node = walker.nextNode() as Text | null
  }
  throw new Error('No se encontró el fragmento en el texto')
}

describe('ValidationResultPage — revisión y marca (ACO-036)', () => {
  it('lee el documento guardado, enseña sus etiquetas y confirma sin marcas', async () => {
    const validated = documento({ estado_anon: 'validado' })
    const validateDocument: ValidateDocumentMock = vi.fn(async () => validated)
    const { getDocument, onContinue, onValidated } = renderReview(
      documento(),
      { validateDocument },
    )

    expect(await screen.findByText(/Teléfono: 600111222/)).toBeDefined()
    expect(
      screen.getByRole('heading', { name: 'Revisión del documento' }),
    ).toBeDefined()
    expect(screen.queryByRole('heading', { name: 'Resultado de la validación' })).toBeNull()
    expect(getDocument).toHaveBeenCalledWith(DOCUMENT_ID)
    expect(replacedItems()).toEqual(['tu nombre'])
    expect(screen.getByText(LABEL_NOTICE)).toBeDefined()
    expect(screen.getByText(OVER_NOTICE)).toBeDefined()
    expect(screen.queryByText(/Confianza|ES_DNI/)).toBeNull()

    fireEvent.click(
      screen.getByRole('button', { name: 'No he encontrado nada más' }),
    )

    await waitFor(() =>
      expect(validateDocument).toHaveBeenCalledWith(DOCUMENT_ID),
    )
    expect(await screen.findByRole('heading', { name: 'Documento validado' })).toBeDefined()
    expect(
      screen.getByRole('heading', { name: 'Resultado de la validación' }),
    ).toBeDefined()
    expect(onValidated).toHaveBeenCalledWith(validated)
    fireEvent.click(
      screen.getByRole('button', { name: CONTINUE_LABEL }),
    )
    expect(onContinue).toHaveBeenCalledTimes(1)
  })

  it('previsualiza, cancela y aplica una marca en puntos de código', async () => {
    const textoConEmoji = '😀 Paciente: 600111222.'
    const inicio = Array.from(textoConEmoji.slice(0, textoConEmoji.indexOf(TEL))).length
    const fin = inicio + TEL.length
    const doc = documento({
      texto: textoConEmoji,
      etiquetas: [],
    })
    const conMarca = documento({
      texto: `${textoConEmoji.slice(0, textoConEmoji.indexOf(TEL))}${MARCA}.`,
      etiquetas: [
        {
          numero: 1,
          etiqueta: MARCA,
          tipo_entidad: 'MARCA_USUARIO',
          fuente: 'paciente',
          confirmada: false,
          posicion_inicio: inicio,
          posicion_fin: inicio + MARCA.length,
        },
      ],
    })
    const markDocument: MarkDocumentMock = vi.fn(async () => conMarca)
    const validateDocument: ValidateDocumentMock = vi.fn(async () =>
      documento({ ...conMarca, estado_anon: 'validado' }),
    )
    const { onValidated } = renderReview(doc, {
      markDocument,
      validateDocument,
    })

    const pre = await screen.findByLabelText('Texto anonimizado')
    selectFragment(pre, TEL)
    expect(await screen.findByText('Vista previa del tramo seleccionado:')).toBeDefined()
    expect(screen.getByText(TEL)).toBeDefined()

    fireEvent.click(screen.getByRole('button', { name: 'Cancelar' }))
    expect(screen.queryByText('Vista previa del tramo seleccionado:')).toBeNull()
    expect(markDocument).not.toHaveBeenCalled()

    selectFragment(pre, TEL)
    fireEvent.click(screen.getByRole('button', { name: 'Aplicar' }))

    await waitFor(() => expect(markDocument).toHaveBeenCalledWith(DOCUMENT_ID, inicio, fin))
    expect(keyDiffersFromUtf16(textoConEmoji, inicio)).toBe(true)
    expect(await screen.findByText('1 marca pendiente aplicada al texto.')).toBeDefined()
    expect(screen.queryByText(TEL)).toBeNull()
    expect(screen.getByLabelText('Texto anonimizado').textContent).toContain(MARCA)
    expect(screen.getByText(MARCA)).toBeDefined()

    fireEvent.click(
      screen.getByRole('button', { name: 'Confirmar marca y enviar' }),
    )
    await waitFor(() =>
      expect(validateDocument).toHaveBeenCalledWith(DOCUMENT_ID),
    )
    expect(onValidated).toHaveBeenCalledWith(
      expect.objectContaining({ estado_anon: 'validado' }),
    )
    expect(await screen.findByRole('heading', { name: 'Documento validado' })).toBeDefined()
    expect(screen.getByLabelText('Texto anonimizado').textContent).not.toContain(TEL)
  })

  it('no marca nada y pide volver a subir si el documento está inválido', async () => {
    const { onRestart, markDocument, validateDocument } = renderReview(
      documento({ posiciones_validas: false }),
    )

    expect(await screen.findByRole('heading', { name: 'Documento no válido' })).toBeDefined()
    expect(screen.getByText(DOC_INVALID_TEXT)).toBeDefined()
    expect(screen.queryByRole('button', { name: 'Aplicar' })).toBeNull()
    expect(
      screen.queryByRole('button', { name: 'No he encontrado nada más' }),
    ).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Probar con otro documento' }))
    expect(onRestart).toHaveBeenCalledTimes(1)
    expect(markDocument).not.toHaveBeenCalled()
    expect(validateDocument).not.toHaveBeenCalled()
  })

  it('pasa a inválido si la marca responde document_invalid', async () => {
    const markDocument: MarkDocumentMock = vi.fn(async () => {
      throw new DocumentsError('document_invalid')
    })
    renderReview(documento({ etiquetas: [] }), { markDocument })

    const pre = await screen.findByLabelText('Texto anonimizado')
    selectFragment(pre, TEL)
    fireEvent.click(screen.getByRole('button', { name: 'Aplicar' }))

    expect(await screen.findByRole('heading', { name: 'Documento no válido' })).toBeDefined()
    expect(screen.getByText(DOC_INVALID_TEXT)).toBeDefined()
    expect(screen.queryByRole('button', { name: 'Aplicar' })).toBeNull()
  })

  it('muestra el aviso de tramo inválido sin cambiar el texto', async () => {
    const markDocument: MarkDocumentMock = vi.fn(async () => {
      throw new DocumentsError('invalid_range')
    })
    renderReview(documento({ etiquetas: [] }), { markDocument })

    const pre = await screen.findByLabelText('Texto anonimizado')
    selectFragment(pre, TEL)
    fireEvent.click(screen.getByRole('button', { name: 'Aplicar' }))

    expect((await screen.findByRole('alert')).textContent).toBe(
      'El tramo seleccionado no es válido. Selecciona otro tramo del texto.',
    )
    expect(screen.getByLabelText('Texto anonimizado').textContent).toContain(TEL)
  })

  it('avisa de la longitud y no ofrece continuar con 30 001 puntos de código', async () => {
    const validated = documento({
      estado_anon: 'validado',
      texto: 'a'.repeat(MAX_CONVERSATION_DOCUMENT_CHARS + 1),
      etiquetas: [],
    })
    const validateDocument: ValidateDocumentMock = vi.fn(async () => validated)
    const { onContinue, onRestart } = renderReview(
      documento({ etiquetas: [] }),
      { validateDocument },
    )

    await screen.findByLabelText('Texto anonimizado')
    fireEvent.click(
      screen.getByRole('button', { name: 'No he encontrado nada más' }),
    )
    expect(await screen.findByText(TOO_LONG_TEXT)).toBeDefined()
    expect(screen.queryByRole('button', { name: CONTINUE_LABEL })).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Probar con otro documento' }))
    expect(onRestart).toHaveBeenCalledTimes(1)
    expect(onContinue).not.toHaveBeenCalled()
  })

  it('muestra un error de carga y permite reintentar o volver a subir', async () => {
    const getDocument: Mock<(id: string) => Promise<DocumentoResponse>> = vi
      .fn()
      .mockRejectedValueOnce(new DocumentsError('document_not_found'))
      .mockResolvedValueOnce(documento())
    const onRestart = vi.fn()
    render(
      <ValidationResultPage
        documentoId={DOCUMENT_ID}
        getDocument={getDocument}
        onContinue={vi.fn()}
        onRestart={onRestart}
      />,
    )

    expect((await screen.findByRole('alert')).textContent).toBe(
      'No se ha encontrado el documento.',
    )
    expect(
      screen.getByRole('heading', { name: 'Revisión del documento' }),
    ).toBeDefined()
    fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }))
    expect(await screen.findByLabelText('Texto anonimizado')).toBeDefined()
    expect(getDocument).toHaveBeenCalledTimes(2)
    expect(onRestart).not.toHaveBeenCalled()
  })
})

describe('canOpenValidatedDocument', () => {
  it('solo admite un documento validado, válido y de hasta 30 000 puntos de código', () => {
    expect(canOpenValidatedDocument(null)).toBe(false)
    expect(
      canOpenValidatedDocument(documento({ estado_anon: 'pendiente' })),
    ).toBe(false)
    expect(
      canOpenValidatedDocument(
        documento({ estado_anon: 'validado', posiciones_validas: false }),
      ),
    ).toBe(false)
    expect(
      canOpenValidatedDocument(
        documento({
          estado_anon: 'validado',
          texto: 'a'.repeat(MAX_CONVERSATION_DOCUMENT_CHARS),
        }),
      ),
    ).toBe(true)
    expect(
      canOpenValidatedDocument(
        documento({
          estado_anon: 'validado',
          texto: 'a'.repeat(MAX_CONVERSATION_DOCUMENT_CHARS + 1),
        }),
      ),
    ).toBe(false)
  })
})

function keyDiffersFromUtf16(text: string, codePointOffset: number): boolean {
  // La selección tras el emoji tiene un desplazamiento en puntos de código
  // distinto del desplazamiento UTF-16 que usaría `String.prototype.indexOf`.
  return codePointOffset !== text.indexOf(TEL)
}
