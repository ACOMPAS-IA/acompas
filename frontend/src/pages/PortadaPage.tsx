import { useEffect, useId, useState } from 'react'
import {
  listarDocumentos,
  type DocumentoListado,
} from '../api/documents.ts'
import './PortadaPage.css'

// Textos al paciente de ACO-046 §8.1.
export const PORTADA_TITLE = 'Tus documentos, más claros'
export const PORTADA_INTRO =
  'Sube un documento y pregúntale a ACOMPAS lo que no entiendas. ACOMPAS no diagnostica ni sustituye al médico.'
export const UPLOAD_ACTION = 'Subir un documento'
export const CONVERSATION_ACTION = 'Conversar con mis documentos'
export const EMPTY_LIST_TEXT = 'Todavía no tienes documentos guardados.'

const STATUS_PENDING = 'Pendiente de revisión'
const STATUS_READY = 'Listo para consultar'
const STATUS_INVALID = 'No se puede usar: vuelve a subir el documento'

function estadoDocumento(documento: DocumentoListado): string {
  if (!documento.posiciones_validas) return STATUS_INVALID
  return documento.estado_anon === 'validado'
    ? STATUS_READY
    : STATUS_PENDING
}

type PortadaPageProps = {
  onUpload: () => void
  onOpenConversation: () => void
  listDocuments?: () => Promise<DocumentoListado[]>
}

// Se monta dentro de AppShell (ACO-017), que ya pinta <main>, la cabecera,
// la navegación y el pie del disclaimer. Sin router ni estado global
// (ACO-032 P2; ACO-046 P1).
export function PortadaPage({
  onUpload,
  onOpenConversation,
  listDocuments = listarDocumentos,
}: PortadaPageProps) {
  const titleId = useId()
  const [documentos, setDocumentos] = useState<DocumentoListado[] | null>(null)

  useEffect(() => {
    let active = true
    listDocuments().then(
      (lista) => {
        if (active) setDocumentos(lista)
      },
      () => {
        // Un fallo del listado deja la portada sin lista: la ficha no fija
        // literal para este caso y la sesión caducada la gestiona useAuthSession.
      },
    )
    return () => {
      active = false
    }
  }, [listDocuments])

  return (
    <section className="portada" aria-labelledby={`${titleId}-title`}>
      <h2 id={`${titleId}-title`} className="portada__title">
        {PORTADA_TITLE}
      </h2>
      <p className="portada__intro">{PORTADA_INTRO}</p>

      <div className="portada__actions">
        <button type="button" className="portada__button" onClick={onUpload}>
          {UPLOAD_ACTION}
        </button>
        <button
          type="button"
          className="portada__button portada__button--secondary"
          onClick={onOpenConversation}
        >
          {CONVERSATION_ACTION}
        </button>
      </div>

      {documentos !== null &&
        (documentos.length === 0 ? (
          <p className="portada__empty">{EMPTY_LIST_TEXT}</p>
        ) : (
          <ul className="portada__list">
            {documentos.map((documento) => (
              <li key={documento.documento_id} className="portada__document">
                <span className="portada__name">{documento.nombre}</span>
                <span className="portada__status">
                  {estadoDocumento(documento)}
                </span>
              </li>
            ))}
          </ul>
        ))}
    </section>
  )
}
