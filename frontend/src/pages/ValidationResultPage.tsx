import { useEffect, useId, useRef, useState } from 'react'
import type { AnonymizationResult } from '../api/anonymization.ts'
import { SessionExpiredError } from '../api/client.ts'
import {
  DocumentsError,
  getDocument as getDocumentRequest,
  markDocument as markDocumentRequest,
  validateDocument as validateDocumentRequest,
  type DocumentoEtiqueta,
  type DocumentoResponse,
} from '../api/documents.ts'
import './ValidationResultPage.css'

type ValidationResultPageProps = {
  result?: AnonymizationResult
  documentoId?: string
  onContinue: () => void
  onRestart: () => void
  onValidated?: (document: DocumentoResponse) => void
  getDocument?: (documentoId: string) => Promise<DocumentoResponse>
  markDocument?: (
    documentoId: string,
    inicio: number,
    fin: number,
  ) => Promise<DocumentoResponse>
  validateDocument?: (documentoId: string) => Promise<DocumentoResponse>
}

// ACO-030, sección 8: el contrato de conversación limita cada documento a
// 30 000 caracteres (MAX_DOCUMENT_CHARS del backend).
export const MAX_CONVERSATION_DOCUMENT_CHARS = 30_000

const RETAINED_TEXT =
  'No se ha podido procesar el documento con garantías. Puedes intentarlo con otra copia.'

const ILLEGIBLE_TEXT =
  'El documento no contiene texto que se pueda leer. Puedes intentarlo con otro documento.'

const TOO_LONG_TEXT =
  'El documento es demasiado largo una vez anonimizado y no se puede usar en la conversación. Prueba con un documento más corto.'

const INVALID_DOCUMENT_TEXT =
  'El documento no se puede revisar porque su contenido ya no es válido. Para borrarlo, pide el borrado por el canal de ACANPAN.'

const LOAD_ERROR_TEXT =
  'No se ha podido cargar el documento. Inténtalo de nuevo.'

const REPLACED_LEAD = 'Hemos sustituido los datos que te identifican:'
const NOTHING_REPLACED = 'No se han detectado datos que te identifiquen.'
const OTHER_DATA = 'otros datos identificativos'

const MARK_REVIEW_TITLE = 'Revisión manual del documento'
const MARK_REVIEW_HELP =
  'Si detectas algún dato identificativo que se haya escapado, selecciónalo en el texto y márcalo. Marcar es opcional: también puedes confirmar sin marcas.'
const MARK_APPLY = 'Aplicar'
const MARK_CANCEL = 'Cancelar'
const CONFIRM_WITH_MARKS = 'Confirmar marca y enviar'
const CONFIRM_WITHOUT_MARKS = 'No he encontrado nada más'

const DOCUMENT_ACTION_ERRORS: Record<string, string> = {
  invalid_request: 'No se ha podido procesar la petición. Inténtalo de nuevo.',
  document_not_found: 'No se ha encontrado el documento.',
  document_not_pending: 'Este documento ya está validado.',
  document_invalid: INVALID_DOCUMENT_TEXT,
  invalid_range:
    'El tramo seleccionado no es válido. Selecciona otro tramo del texto.',
  forbidden: 'No tienes permiso para modificar este documento.',
  document_failed: 'No se ha podido guardar el cambio. Inténtalo de nuevo.',
  request_failed: 'No se ha podido guardar el cambio. Inténtalo de nuevo.',
}

// Las etiquetas de las entidades son códigos internos (`ES_DNI`, `DATE_TIME`).
// El paciente ve el texto anonimizado con `[DNI]` o `[FECHA_NACIMIENTO]`, así
// que aquí se traducen a lenguaje natural y se ordenan por importancia: primero
// sus datos, después las otras personas y al final los lugares.
const REPLACED_LABELS: ReadonlyArray<readonly [readonly string[], string]> = [
  [['PACIENTE'], 'tu nombre'],
  [['ES_DNI'], 'tu DNI'],
  [['ES_NIE'], 'tu NIE'],
  [['ES_HISTORIA_CLINICA'], 'tu número de historia clínica'],
  [['ID_ASEGURAMIENTO'], 'tu número de aseguramiento'],
  [['ID_CONTACTO_ASISTENCIAL'], 'tu número de contacto asistencial'],
  [['DATE_TIME'], 'tu fecha de nacimiento'],
  [['PHONE_NUMBER'], 'teléfonos'],
  [['EMAIL_ADDRESS'], 'correos electrónicos'],
  [['CALLE'], 'direcciones'],
  [['PERSONAL_SANITARIO'], 'nombres del personal sanitario'],
  [['FAMILIAR'], 'nombres de familiares'],
  [['PERSON'], 'nombres de personas'],
  [['HOSPITAL'], 'el hospital'],
  [['CENTRO_SALUD'], 'el centro de salud'],
  [['INSTITUCION'], 'instituciones'],
  [['TERRITORIO'], 'localidades'],
  [['ID_EMPLEO_PERSONAL_SANITARIO'], 'identificadores del personal sanitario'],
  [['ID_TITULACION_PERSONAL_SANITARIO'], 'titulaciones del personal sanitario'],
]

const LABEL_NOTICE =
  'Los corchetes son una ayuda para leer el texto. Pueden no acertar con el papel de la persona: [PERSONA_1] puede ser un médico o un familiar. Lo importante es que el dato que te identifica ya no está, aunque la etiqueta no acierte con el rol.'

const OVER_NOTICE =
  'También puede pasar lo contrario: que hayamos sustituido un dato que te ayudaba a entender el informe, como una fecha. Es deliberado. Ante la duda, preferimos quitar el dato a dejar escapar algo que te identifique.'

// Traduce el recuento por tipo a la lista que ve el paciente. Un tipo que no
// esté en la tabla no se adivina: se agrupa como «otros datos identificativos».
// eslint-disable-next-line react-refresh/only-export-components -- Predicado compartido y probado para impedir que se muestren códigos internos.
export function replacedDataLabels(
  entitiesCount: Record<string, number>,
): string[] {
  const known = new Set(REPLACED_LABELS.flatMap(([types]) => types))
  const labels = REPLACED_LABELS.filter(([types]) =>
    types.some((type) => (entitiesCount[type] ?? 0) > 0),
  ).map(([, label]) => label)

  const hasUnknown = Object.entries(entitiesCount).some(
    ([type, count]) => count > 0 && !known.has(type),
  )
  if (hasUnknown) labels.push(OTHER_DATA)

  return labels
}

// Se cuenta por puntos de código, como UploadPage y el len() de Python del
// backend; .length cuenta unidades UTF-16 y rechazaría texto admitido.
// eslint-disable-next-line react-refresh/only-export-components -- Predicado compartido y probado para impedir navegar con un documento no admitido por ACO-030.
export function canOpenConversation(
  result: AnonymizationResult | null,
): boolean {
  if (result === null || result.status !== 'validado') return false
  const { anonymized_text: text } = result
  return (
    text !== null &&
    Array.from(text).length <= MAX_CONVERSATION_DOCUMENT_CHARS
  )
}

// eslint-disable-next-line react-refresh/only-export-components -- Predicado compartido con AuthGate para la puerta de ACO-030 y ADR-027.
export function canOpenValidatedDocument(
  document: DocumentoResponse | null,
): boolean {
  return (
    document !== null &&
    document.estado_anon === 'validado' &&
    document.posiciones_validas &&
    Array.from(document.texto).length <= MAX_CONVERSATION_DOCUMENT_CHARS
  )
}

function countsFromLabels(
  etiquetas: DocumentoEtiqueta[],
): Record<string, number> {
  const counts: Record<string, number> = {}
  for (const etiqueta of etiquetas) {
    if (etiqueta.fuente === 'paciente') continue
    if (etiqueta.tipo_entidad === 'MARCA_USUARIO') continue
    counts[etiqueta.tipo_entidad] =
      (counts[etiqueta.tipo_entidad] ?? 0) + 1
  }
  return counts
}

type Segment = {
  text: string
  etiqueta?: DocumentoEtiqueta
}

// Divide el texto canónico por puntos de código para respetar las posiciones
// de la API aunque haya emojis o caracteres fuera del BMP.
function buildSegments(document: DocumentoResponse): Segment[] {
  const chars = Array.from(document.texto)
  if (!document.posiciones_validas) {
    return [{ text: document.texto }]
  }

  const etiquetas = [...document.etiquetas]
    .filter(
      (etiqueta) =>
        etiqueta.posicion_inicio >= 0 &&
        etiqueta.posicion_fin <= chars.length &&
        etiqueta.posicion_inicio < etiqueta.posicion_fin,
    )
    .sort((left, right) => left.posicion_inicio - right.posicion_inicio)

  const segments: Segment[] = []
  let cursor = 0
  for (const etiqueta of etiquetas) {
    if (etiqueta.posicion_inicio < cursor) continue
    if (etiqueta.posicion_inicio > cursor) {
      segments.push({
        text: chars.slice(cursor, etiqueta.posicion_inicio).join(''),
      })
    }
    segments.push({
      text: chars
        .slice(etiqueta.posicion_inicio, etiqueta.posicion_fin)
        .join(''),
      etiqueta,
    })
    cursor = etiqueta.posicion_fin
  }
  if (cursor < chars.length) {
    segments.push({ text: chars.slice(cursor).join('') })
  }
  return segments
}

type TextSelection = {
  inicio: number
  fin: number
  text: string
}

function selectionFromDom(container: HTMLElement): TextSelection | null {
  const selection = window.getSelection()
  if (!selection || selection.rangeCount === 0) return null
  const range = selection.getRangeAt(0)
  if (range.collapsed) return null
  if (
    !container.contains(range.startContainer) ||
    !container.contains(range.endContainer)
  ) {
    return null
  }

  const before = window.document.createRange()
  before.selectNodeContents(container)
  before.setEnd(range.startContainer, range.startOffset)
  const selected = range.toString()
  if (selected.length === 0) return null

  const full = container.textContent ?? ''
  const startUnits = before.toString().length
  if (full.slice(startUnits, startUnits + selected.length) !== selected) {
    return null
  }
  const inicio = Array.from(full.slice(0, startUnits)).length
  return {
    inicio,
    fin: inicio + Array.from(selected).length,
    text: selected,
  }
}

function actionErrorMessage(failure: unknown): string | null {
  if (failure instanceof SessionExpiredError) return null
  if (failure instanceof DocumentsError) {
    return (
      DOCUMENT_ACTION_ERRORS[failure.detail] ??
      DOCUMENT_ACTION_ERRORS.request_failed
    )
  }
  return DOCUMENT_ACTION_ERRORS.request_failed
}

function ReplacedSummary({ counts }: { counts: Record<string, number> }) {
  const replaced = replacedDataLabels(counts)
  return (
    <>
      <p className="result__text">
        {replaced.length === 0 ? NOTHING_REPLACED : REPLACED_LEAD}
      </p>
      {replaced.length > 0 && (
        <ul className="result__replaced">
          {replaced.map((label) => (
            <li key={label} className="result__replaced-item">
              {label}
            </li>
          ))}
        </ul>
      )}
    </>
  )
}

function Notices() {
  return (
    <>
      <p className="result__notice">{LABEL_NOTICE}</p>
      <p className="result__notice">{OVER_NOTICE}</p>
    </>
  )
}

type DocumentReviewProps = Omit<ValidationResultPageProps, 'result'> & {
  documentoId: string
}

function DocumentReview({
  documentoId,
  onContinue,
  onRestart,
  onValidated,
  getDocument = getDocumentRequest,
  markDocument = markDocumentRequest,
  validateDocument = validateDocumentRequest,
}: DocumentReviewProps) {
  const titleId = useId()
  const textRef = useRef<HTMLPreElement>(null)
  const onValidatedRef = useRef(onValidated)
  const [doc, setDoc] = useState<DocumentoResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [loadAttempt, setLoadAttempt] = useState(0)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [selection, setSelection] = useState<TextSelection | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [busy, setBusy] = useState<'mark' | 'validate' | null>(null)
  const title =
    doc?.estado_anon === 'validado'
      ? 'Resultado de la validación'
      : 'Revisión del documento'

  useEffect(() => {
    onValidatedRef.current = onValidated
  }, [onValidated])

  useEffect(() => {
    let active = true
    getDocument(documentoId)
      .then((loaded) => {
        if (!active) return
        setDoc(loaded)
        // Un documento que ya estaba validado sigue siendo la puerta de la
        // conversación aunque no se haya confirmado en esta pantalla.
        if (loaded.estado_anon === 'validado') {
          onValidatedRef.current?.(loaded)
        }
      })
      .catch((failure: unknown) => {
        if (!active) return
        if (failure instanceof SessionExpiredError) return
        if (
          failure instanceof DocumentsError &&
          failure.detail === 'document_not_found'
        ) {
          setLoadError(DOCUMENT_ACTION_ERRORS.document_not_found)
          return
        }
        setLoadError(LOAD_ERROR_TEXT)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [documentoId, getDocument, loadAttempt])

  function captureSelection() {
    if (!textRef.current || !doc || doc.estado_anon !== 'pendiente') return
    if (!doc.posiciones_validas) return
    setSelection(selectionFromDom(textRef.current))
    setActionError(null)
  }

  function cancelSelection() {
    setSelection(null)
    setActionError(null)
    window.getSelection()?.removeAllRanges()
  }

  function applyMark() {
    if (!selection || !doc || busy !== null) return
    setBusy('mark')
    setActionError(null)
    markDocument(documentoId, selection.inicio, selection.fin)
      .then((updated) => {
        setDoc(updated)
        setSelection(null)
        window.getSelection()?.removeAllRanges()
      })
      .catch((failure: unknown) => {
        const message = actionErrorMessage(failure)
        if (message === null) return
        if (
          failure instanceof DocumentsError &&
          failure.detail === 'document_invalid'
        ) {
          setDoc((current) =>
            current ? { ...current, posiciones_validas: false } : current,
          )
          setSelection(null)
          setActionError(null)
          return
        }
        setActionError(message)
      })
      .finally(() => setBusy(null))
  }

  function confirmDocument() {
    if (!doc || busy !== null) return
    setBusy('validate')
    setActionError(null)
    validateDocument(documentoId)
      .then((updated) => {
        setDoc(updated)
        setSelection(null)
        window.getSelection()?.removeAllRanges()
        onValidated?.(updated)
      })
      .catch((failure: unknown) => {
        const message = actionErrorMessage(failure)
        if (message === null) return
        if (
          failure instanceof DocumentsError &&
          failure.detail === 'document_invalid'
        ) {
          setDoc((current) =>
            current ? { ...current, posiciones_validas: false } : current,
          )
          setSelection(null)
          setActionError(null)
          return
        }
        setActionError(message)
      })
      .finally(() => setBusy(null))
  }

  if (loading) {
    return (
      <section className="result" aria-labelledby={titleId}>
        <h2 id={titleId} className="result__title">
          {title}
        </h2>
        <p className="result__status" role="status">
          Cargando documento…
        </p>
      </section>
    )
  }

  if (loadError !== null || doc === null) {
    return (
      <section className="result" aria-labelledby={titleId}>
        <h2 id={titleId} className="result__title">
          {title}
        </h2>
        <p className="result__error" role="alert">
          {loadError ?? LOAD_ERROR_TEXT}
        </p>
        <button
          type="button"
          className="result__button"
          onClick={() => {
            setLoading(true)
            setLoadError(null)
            setLoadAttempt((attempt) => attempt + 1)
          }}
        >
          Reintentar
        </button>
        <button
          type="button"
          className="result__button result__button--secondary"
          onClick={onRestart}
        >
          Probar con otro documento
        </button>
      </section>
    )
  }

  const counts = countsFromLabels(doc.etiquetas)
  const valid = doc.estado_anon === 'validado'

  if (valid) {
    const canContinue = canOpenValidatedDocument(doc)
    return (
      <section className="result" aria-labelledby={titleId}>
        <h2 id={titleId} className="result__title">
          {title}
        </h2>
        <h3 className="result__subtitle">Documento validado</h3>
        <ReplacedSummary counts={counts} />
        <Notices />
        <h3 className="result__subtitle">Texto anonimizado</h3>
        <pre className="result__anonymized" aria-label="Texto anonimizado">
          {doc.texto}
        </pre>
        {canContinue ? (
          <button
            type="button"
            className="result__button"
            onClick={onContinue}
          >
            Continuar a la conversación
          </button>
        ) : (
          <>
            <p className="result__text">{TOO_LONG_TEXT}</p>
            <button
              type="button"
              className="result__button"
              onClick={onRestart}
            >
              Probar con otro documento
            </button>
          </>
        )}
      </section>
    )
  }

  if (!doc.posiciones_validas) {
    return (
      <section className="result" aria-labelledby={titleId}>
        <h2 id={titleId} className="result__title">
          {title}
        </h2>
        <h3 className="result__subtitle">Documento no válido</h3>
        <p className="result__text">{INVALID_DOCUMENT_TEXT}</p>
        <button type="button" className="result__button" onClick={onRestart}>
          Probar con otro documento
        </button>
      </section>
    )
  }

  const pendingMarks = doc.etiquetas.filter(
    (etiqueta) => etiqueta.fuente === 'paciente',
  )
  const confirmLabel =
    pendingMarks.length > 0 ? CONFIRM_WITH_MARKS : CONFIRM_WITHOUT_MARKS
  const segments = buildSegments(doc)

  return (
    <section className="result" aria-labelledby={titleId}>
      <h2 id={titleId} className="result__title">
        {title}
      </h2>

      <ReplacedSummary counts={counts} />
      <Notices />

      <h3 className="result__subtitle">Texto anonimizado</h3>
      <pre
        ref={textRef}
        className="result__anonymized"
        aria-label="Texto anonimizado"
        onMouseUp={captureSelection}
        onKeyUp={captureSelection}
        onTouchEnd={captureSelection}
      >
        {segments.map((segment, index) =>
          segment.etiqueta ? (
            <span
              key={`${index}-${segment.etiqueta.posicion_inicio}`}
              className={
                segment.etiqueta.fuente === 'paciente'
                  ? 'result__label result__label--mark'
                  : 'result__label'
              }
            >
              {segment.text}
            </span>
          ) : (
            <span key={index}>{segment.text}</span>
          ),
        )}
      </pre>

      <div className="result__review">
        <h3 className="result__subtitle">{MARK_REVIEW_TITLE}</h3>
        <p className="result__text">{MARK_REVIEW_HELP}</p>

        {pendingMarks.length > 0 && (
          <p className="result__marks" role="status">
            {pendingMarks.length === 1
              ? '1 marca pendiente aplicada al texto.'
              : `${pendingMarks.length} marcas pendientes aplicadas al texto.`}
          </p>
        )}

        {selection && (
          <div className="result__selection">
            <p className="result__text">Vista previa del tramo seleccionado:</p>
            <p className="result__preview">{selection.text}</p>
            <div className="result__actions">
              <button
                type="button"
                className="result__button"
                onClick={applyMark}
                disabled={busy !== null}
              >
                {MARK_APPLY}
              </button>
              <button
                type="button"
                className="result__button result__button--secondary"
                onClick={cancelSelection}
                disabled={busy !== null}
              >
                {MARK_CANCEL}
              </button>
            </div>
          </div>
        )}

        {actionError && (
          <p className="result__error" role="alert">
            {actionError}
          </p>
        )}

        <button
          type="button"
          className="result__button"
          onClick={confirmDocument}
          disabled={busy !== null}
        >
          {busy === 'validate' ? 'Validando…' : confirmLabel}
        </button>
      </div>
    </section>
  )
}

// Se monta dentro de AppShell (ACO-017), que ya pinta <main>, la cabecera,
// la navegación y el pie del disclaimer.
export function ValidationResultPage({
  result,
  documentoId,
  onContinue,
  onRestart,
  onValidated,
  getDocument = getDocumentRequest,
  markDocument = markDocumentRequest,
  validateDocument = validateDocumentRequest,
}: ValidationResultPageProps) {
  const titleId = useId()

  if (documentoId !== undefined) {
    return (
      <DocumentReview
        documentoId={documentoId}
        onContinue={onContinue}
        onRestart={onRestart}
        onValidated={onValidated}
        getDocument={getDocument}
        markDocument={markDocument}
        validateDocument={validateDocument}
      />
    )
  }

  if (result === undefined) {
    return null
  }

  const validated =
    result.status === 'validado' && result.anonymized_text !== null
  const canContinue = canOpenConversation(result)
  const replaced = replacedDataLabels(result.entities_count)

  return (
    <section className="result" aria-labelledby={titleId}>
      <h2 id={titleId} className="result__title">
        Resultado de la validación
      </h2>

      {validated && (
        <>
          <h3 className="result__subtitle">Documento validado</h3>

          <p className="result__text">
            {replaced.length === 0 ? NOTHING_REPLACED : REPLACED_LEAD}
          </p>

          {replaced.length > 0 && (
            <ul className="result__replaced">
              {replaced.map((label) => (
                <li key={label} className="result__replaced-item">
                  {label}
                </li>
              ))}
            </ul>
          )}

          <p className="result__notice">{LABEL_NOTICE}</p>
          <p className="result__notice">{OVER_NOTICE}</p>

          <h3 className="result__subtitle">Texto anonimizado</h3>
          <pre className="result__anonymized">{result.anonymized_text}</pre>

          {canContinue ? (
            <button
              type="button"
              className="result__button"
              onClick={onContinue}
            >
              Continuar a la conversación
            </button>
          ) : (
            <>
              <p className="result__text">{TOO_LONG_TEXT}</p>
              <button
                type="button"
                className="result__button"
                onClick={onRestart}
              >
                Probar con otro documento
              </button>
            </>
          )}
        </>
      )}

      {result.status === 'retenido' && (
        <>
          <h3 className="result__subtitle">Documento retenido</h3>
          <p className="result__text">{RETAINED_TEXT}</p>
          <button type="button" className="result__button" onClick={onRestart}>
            Probar con otro documento
          </button>
        </>
      )}

      {result.status === 'ilegible' && (
        <>
          <h3 className="result__subtitle">Documento ilegible</h3>
          <p className="result__text">{ILLEGIBLE_TEXT}</p>
          <button type="button" className="result__button" onClick={onRestart}>
            Probar con otro documento
          </button>
        </>
      )}
    </section>
  )
}
