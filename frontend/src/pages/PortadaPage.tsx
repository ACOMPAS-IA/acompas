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
const STATUS_INVALID =
  'No se puede usar. Para borrarlo, pide el borrado por el canal de ACANPAN.'

function esListoParaConsultar(documento: DocumentoListado): boolean {
  return documento.estado_anon === 'validado' && documento.posiciones_validas
}

function esPendiente(documento: DocumentoListado): boolean {
  return documento.estado_anon === 'pendiente' && documento.posiciones_validas
}

function estadoDocumento(documento: DocumentoListado): string {
  if (!documento.posiciones_validas) return STATUS_INVALID
  return documento.estado_anon === 'validado'
    ? STATUS_READY
    : STATUS_PENDING
}

// Los nombres repetidos de los documentos listos para consultar llevan el
// mismo ordinal que la conversación (ACO-044 P4): solo cuenta ese subconjunto,
// en el orden de `creado_en` que llega del servidor.
function nombresLista(documentos: DocumentoListado[]): string[] {
  const totales = new Map<string, number>()
  for (const documento of documentos) {
    if (!esListoParaConsultar(documento)) continue
    totales.set(documento.nombre, (totales.get(documento.nombre) ?? 0) + 1)
  }
  const vistos = new Map<string, number>()
  return documentos.map((documento) => {
    if (!esListoParaConsultar(documento)) return documento.nombre
    if ((totales.get(documento.nombre) ?? 0) < 2) return documento.nombre
    const ordinal = (vistos.get(documento.nombre) ?? 0) + 1
    vistos.set(documento.nombre, ordinal)
    return `${documento.nombre} (${ordinal})`
  })
}

type PortadaPageProps = {
  onUpload: () => void
  onOpenConversation: () => void
  onOpenDocument: (documentoId: string) => void
  listDocuments?: () => Promise<DocumentoListado[]>
}

// Se monta dentro de AppShell (ACO-017), que ya pinta <main>, la cabecera,
// la navegación y el pie del disclaimer. Sin router ni estado global
// (ACO-032 P2; ACO-046 P1).
export function PortadaPage({
  onUpload,
  onOpenConversation,
  onOpenDocument,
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

  const nombres = documentos === null ? [] : nombresLista(documentos)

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
            {documentos.map((documento, index) => {
              const contenido = (
                <>
                  <span className="portada__name">{nombres[index]}</span>
                  <span className="portada__status">
                    {estadoDocumento(documento)}
                  </span>
                </>
              )
              return (
                <li key={documento.documento_id} className="portada__document">
                  {esPendiente(documento) ? (
                    <button
                      type="button"
                      className="portada__document-button"
                      onClick={() => onOpenDocument(documento.documento_id)}
                    >
                      {contenido}
                    </button>
                  ) : (
                    contenido
                  )}
                </li>
              )
            })}
          </ul>
        ))}
    </section>
  )
}
