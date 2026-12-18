import { useId, useState } from 'react'
import type { ChangeEvent, FormEvent } from 'react'
import { AnonymizationError } from '../api/anonymization.ts'
import { SessionExpiredError } from '../api/client.ts'
import {
  DocumentsError,
  uploadDocument as uploadDocumentRequest,
  uploadTextDocument,
  type AltaDocumento,
} from '../api/documents.ts'
import './UploadPage.css'

// Límites de las fichas ACO-032 (sección 8.2) y ACO-035 (sección 8.1).
// 128 KiB es el peor caso UTF-8 de 30 000 caracteres (4 bytes por punto de
// código); 20 000 000 bytes es el máximo del endpoint de fichero.
const MAX_TEXT_FILE_BYTES = 128 * 1024
const MAX_TEXT_CHARS = 30_000
const MAX_UPLOAD_BYTES = 20_000_000

// El `.txt` se lee y se valida en el cliente; los otros cuatro formatos se
// envían tal cual y el servidor decide por la firma (ACO-035, sección 8.1).
const TEXT_EXTENSION = '.txt'
const FILE_EXTENSIONS = ['.pdf', '.jpg', '.jpeg', '.png'] as const

// El literal del 415 (ACO-057, tabla 8.3). El rechazo local no reutiliza este
// texto: el `.txt` también se admite, así que el aviso local lo nombra.
const SERVER_FORMAT_ERROR =
  'El formato del documento no es compatible. Usa un PDF, un JPG o un PNG.'
const LOCAL_FORMAT_ERROR =
  'El formato del documento no es compatible. Usa un TXT, un PDF, un JPG o un PNG.'
const TEXT_LIMIT_ERROR = 'El documento supera el máximo de 30 000 caracteres.'
const FILE_LIMIT_ERROR = 'El documento supera el máximo de 20 MB.'
const ENCODING_ERROR = 'El fichero no está codificado en UTF-8.'
const READ_ERROR = 'No se ha podido leer el fichero. Inténtalo de nuevo.'

const ERROR_MESSAGES: Record<string, string> = {
  invalid_request: 'No se ha podido procesar la petición. Inténtalo de nuevo.',
  text_too_long: TEXT_LIMIT_ERROR,
  file_too_large: FILE_LIMIT_ERROR,
  unsupported_format: SERVER_FORMAT_ERROR,
  extraction_not_configured:
    'El servicio de extracción no está disponible. Avisa al equipo.',
  anonymization_not_configured:
    'El servicio de anonimización no está disponible. Avisa al equipo.',
  forbidden: 'No tienes permiso para subir documentos.',
  auth_unavailable:
    'El servicio de autenticación no está disponible. Inténtalo de nuevo.',
  request_failed: 'No se ha podido anonimizar el documento. Inténtalo de nuevo.',
}

type UploadPageProps = {
  onResult: (outcome: AltaDocumento) => void
  // Abre la conversación con los documentos validados del paciente, sin subir
  // nada (ACO-044, P8). ACO-046 lo sustituye por la portada.
  onOpenConversation?: () => void
  uploadText?: (text: string) => Promise<AltaDocumento>
  uploadFile?: (file: File) => Promise<AltaDocumento>
}

type Phase = 'idle' | 'reading' | 'submitting'

// Devuelve la extensión en minúsculas con el punto, o cadena vacía. El nombre
// solo se usa aquí: no se copia a la interfaz, a los errores ni a los estados
// visibles (ACO-032, sección 4).
function extensionOf(name: string): string {
  const dot = name.lastIndexOf('.')
  return dot === -1 ? '' : name.slice(dot).toLowerCase()
}

function isFileExtension(extension: string): extension is '.pdf' | '.jpg' | '.jpeg' | '.png' {
  return (FILE_EXTENSIONS as readonly string[]).includes(extension)
}

// Se monta dentro de AppShell (ACO-017), que ya pinta <main>, la cabecera,
// la navegación y el pie del disclaimer.
export function UploadPage({
  onResult,
  onOpenConversation,
  uploadText = uploadTextDocument,
  uploadFile = uploadDocumentRequest,
}: UploadPageProps) {
  const fileId = useId()
  const [file, setFile] = useState<File | null>(null)
  const [phase, setPhase] = useState<Phase>('idle')
  const [error, setError] = useState<string | null>(null)
  // Solo un fallo de la llamada habilita «Reintentar» con el mismo fichero.
  const [canRetry, setCanRetry] = useState(false)

  const busy = phase !== 'idle'

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    setFile(event.target.files?.[0] ?? null)
    setError(null)
    setCanRetry(false)
  }

  // La caducidad de sesión no es un error local: la gestiona useAuthSession,
  // que desmonta el flujo y vuelve al login.
  function failWith(failure: unknown) {
    setPhase('idle')
    if (failure instanceof SessionExpiredError) return
    if (
      failure instanceof AnonymizationError ||
      failure instanceof DocumentsError
    ) {
      setError(ERROR_MESSAGES[failure.detail] ?? ERROR_MESSAGES.request_failed)
    } else {
      setError(ERROR_MESSAGES.request_failed)
    }
    setCanRetry(true)
  }

  async function submitFile(selected: File) {
    setPhase('submitting')
    try {
      const result = await uploadFile(selected)
      setPhase('idle')
      onResult(result)
    } catch (failure) {
      failWith(failure)
    }
  }

  async function submitText(selected: File) {
    setPhase('reading')
    let buffer: ArrayBuffer
    try {
      buffer = await selected.arrayBuffer()
    } catch {
      setPhase('idle')
      setError(READ_ERROR)
      return
    }

    let text: string
    try {
      // `fatal: true` rechaza los bytes inválidos en vez de sustituirlos por
      // U+FFFD: así se cumple el requisito de UTF-8 real.
      text = new TextDecoder('utf-8', { fatal: true }).decode(buffer)
    } catch {
      setPhase('idle')
      setError(ENCODING_ERROR)
      return
    }

    if (Array.from(text).length > MAX_TEXT_CHARS) {
      setPhase('idle')
      setError(TEXT_LIMIT_ERROR)
      return
    }

    setPhase('submitting')
    try {
      const result = await uploadText(text)
      setPhase('idle')
      onResult(result)
    } catch (failure) {
      failWith(failure)
    }
  }

  async function submit() {
    if (!file || busy) return

    setError(null)
    setCanRetry(false)

    const extension = extensionOf(file.name)
    const isText = extension === TEXT_EXTENSION

    if (!isText && !isFileExtension(extension)) {
      setError(LOCAL_FORMAT_ERROR)
      return
    }

    if (isText) {
      if (file.size > MAX_TEXT_FILE_BYTES) {
        setError(TEXT_LIMIT_ERROR)
        return
      }
      await submitText(file)
      return
    }

    if (file.size > MAX_UPLOAD_BYTES) {
      setError(FILE_LIMIT_ERROR)
      return
    }
    await submitFile(file)
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    void submit()
  }

  const buttonLabel = busy
    ? 'Procesando…'
    : canRetry
      ? 'Reintentar'
      : 'Subir y anonimizar'

  return (
    <section className="upload" aria-labelledby={`${fileId}-title`}>
      <h2 id={`${fileId}-title`} className="upload__title">
        Subir documento
      </h2>
      <p className="upload__intro">
        Selecciona un documento sintético en formato .txt. ACOMPAS lo
        anonimizará antes de que puedas consultarlo.
      </p>

      <form className="upload__form" onSubmit={handleSubmit}>
        <label className="upload__label" htmlFor={fileId}>
          Documento (.txt, .pdf, .jpg o .png)
        </label>
        <input
          id={fileId}
          className="upload__input"
          type="file"
          accept=".txt,.pdf,.jpg,.jpeg,.png"
          onChange={handleFileChange}
        />
        <button
          type="submit"
          className="upload__button"
          disabled={!file || busy}
          aria-busy={busy || undefined}
        >
          {buttonLabel}
        </button>
      </form>

      {phase === 'reading' && (
        <p className="upload__status" role="status">
          Leyendo el fichero…
        </p>
      )}
      {phase === 'submitting' && (
        <p className="upload__status" role="status">
          Subiendo y anonimizando… La primera vez puede tardar mientras se carga
          el modelo.
        </p>
      )}
      {error && (
        <p className="upload__error" role="alert">
          {error}
        </p>
      )}

      {onOpenConversation && (
        <p className="upload__conversation">
          <button
            type="button"
            className="upload__link"
            // Durante la subida no: al terminar, la promesa llevaría la
            // pantalla al resultado aunque ya se hubiera abierto la conversación.
            disabled={busy}
            onClick={onOpenConversation}
          >
            Conversar con mis documentos
          </button>
        </p>
      )}
    </section>
  )
}
