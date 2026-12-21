import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { DocumentoListado } from '../api/documents.ts'
import {
  CONVERSATION_ACTION,
  EMPTY_LIST_TEXT,
  PORTADA_INTRO,
  PORTADA_TITLE,
  PortadaPage,
  UPLOAD_ACTION,
} from './PortadaPage.tsx'

const STATUS_INVALID =
  'No se puede usar. Para borrarlo, pide el borrado por el canal de ACANPAN.'

const PENDING: DocumentoListado = {
  documento_id: '03600000-0000-4000-8000-000000000001',
  nombre: 'Documento · 17 dic 2026',
  estado_anon: 'pendiente',
  posiciones_validas: true,
  creado_en: '2026-12-17T10:00:00',
}

const READY: DocumentoListado = {
  ...PENDING,
  documento_id: '03600000-0000-4000-8000-000000000002',
  nombre: 'Documento · 16 dic 2026',
  estado_anon: 'validado',
  creado_en: '2026-12-16T10:00:00',
}

const INVALID: DocumentoListado = {
  ...READY,
  documento_id: '03600000-0000-4000-8000-000000000003',
  nombre: 'Documento · 15 dic 2026',
  posiciones_validas: false,
  creado_en: '2026-12-15T10:00:00',
}

afterEach(cleanup)

function renderPortada(
  documentos: DocumentoListado[] = [],
  listDocuments = vi.fn(async () => documentos),
) {
  const onUpload = vi.fn()
  const onOpenConversation = vi.fn()
  const onOpenDocument = vi.fn()
  const view = render(
    <PortadaPage
      onUpload={onUpload}
      onOpenConversation={onOpenConversation}
      onOpenDocument={onOpenDocument}
      listDocuments={listDocuments}
    />,
  )
  return {
    ...view,
    onUpload,
    onOpenConversation,
    onOpenDocument,
    listDocuments,
  }
}

describe('PortadaPage', () => {
  it('muestra título, explicación y las dos acciones', async () => {
    const { onUpload, onOpenConversation, listDocuments } = renderPortada()

    expect(
      screen.getByRole('heading', { name: 'Tus documentos, más claros' }),
    ).toBeDefined()
    expect(screen.getByText(PORTADA_TITLE)).toBeDefined()
    expect(screen.getByText(PORTADA_INTRO)).toBeDefined()

    const upload = screen.getByRole('button', { name: 'Subir un documento' })
    const conversation = screen.getByRole('button', {
      name: 'Conversar con mis documentos',
    })
    expect(upload.getAttribute('type')).toBe('button')
    expect(conversation.getAttribute('type')).toBe('button')

    fireEvent.click(upload)
    expect(onUpload).toHaveBeenCalledTimes(1)
    expect(onOpenConversation).not.toHaveBeenCalled()

    fireEvent.click(conversation)
    expect(onOpenConversation).toHaveBeenCalledTimes(1)

    await screen.findByText(EMPTY_LIST_TEXT)
    expect(listDocuments).toHaveBeenCalledTimes(1)
  })

  it('muestra el literal de lista vacía cuando no hay documentos', async () => {
    renderPortada([])

    expect(await screen.findByText(EMPTY_LIST_TEXT)).toBeDefined()
    expect(screen.queryByRole('list')).toBeNull()
  })

  it.each([
    [PENDING, 'Pendiente de revisión'],
    [READY, 'Listo para consultar'],
    [INVALID, STATUS_INVALID],
    // Las posiciones inválidas mandan sobre el estado guardado.
    [{ ...PENDING, posiciones_validas: false }, STATUS_INVALID],
  ] as const)(
    'muestra nombre y estado de %o',
    async (documento, estado) => {
      renderPortada([documento])

      const item = await screen.findByText(documento.nombre)
      expect(item.closest('li')?.textContent).toContain(estado)
      expect(screen.queryByText(EMPTY_LIST_TEXT)).toBeNull()
    },
  )

  it('pinta la lista en el orden que llega del servidor', async () => {
    renderPortada([PENDING, READY])

    const items = await screen.findAllByRole('listitem')
    expect(items.map((item) => item.textContent)).toEqual([
      `${PENDING.nombre}Pendiente de revisión`,
      `${READY.nombre}Listo para consultar`,
    ])
  })

  it('permite retomar un documento pendiente desde la lista', async () => {
    const { onOpenDocument } = renderPortada([
      PENDING,
      READY,
      INVALID,
      { ...PENDING, documento_id: '03600000-0000-4000-8000-000000000004', posiciones_validas: false },
    ])

    const button = await screen.findByRole('button', {
      name: /Documento · 17 dic 2026/,
    })
    expect(button.getAttribute('type')).toBe('button')
    fireEvent.click(button)
    expect(onOpenDocument).toHaveBeenCalledWith(PENDING.documento_id)
    expect(onOpenDocument).toHaveBeenCalledTimes(1)

    expect(screen.getByText(READY.nombre).closest('button')).toBeNull()
    expect(screen.getByText(INVALID.nombre).closest('button')).toBeNull()
  })

  it('numera los nombres repetidos de los documentos listos para consultar', async () => {
    const repetido = 'Documento · 21 dic 2026'
    const primeros: DocumentoListado = {
      ...READY,
      documento_id: '03600000-0000-4000-8000-000000000010',
      nombre: repetido,
      creado_en: '2026-12-21T09:00:00',
    }
    const pendiente: DocumentoListado = {
      ...PENDING,
      documento_id: '03600000-0000-4000-8000-000000000011',
      nombre: repetido,
      creado_en: '2026-12-21T10:00:00',
    }
    const segundo: DocumentoListado = {
      ...READY,
      documento_id: '03600000-0000-4000-8000-000000000012',
      nombre: repetido,
      creado_en: '2026-12-21T11:00:00',
    }
    const invalido: DocumentoListado = {
      ...INVALID,
      documento_id: '03600000-0000-4000-8000-000000000013',
      nombre: repetido,
      creado_en: '2026-12-21T12:00:00',
    }

    renderPortada([primeros, pendiente, segundo, invalido])

    const items = await screen.findAllByRole('listitem')
    expect(items.map((item) => item.textContent)).toEqual([
      `${repetido} (1)Listo para consultar`,
      `${repetido}Pendiente de revisión`,
      `${repetido} (2)Listo para consultar`,
      `${repetido}${STATUS_INVALID}`,
    ])
  })

  it('omite la lista si falla la carga y mantiene las acciones', async () => {
    const listDocuments = vi.fn(async () => {
      throw new Error('fallo simulado')
    })
    const { onUpload } = renderPortada([], listDocuments)

    await vi.waitFor(() => expect(listDocuments).toHaveBeenCalledTimes(1))
    expect(screen.queryByRole('list')).toBeNull()
    expect(screen.queryByText(EMPTY_LIST_TEXT)).toBeNull()
    expect(screen.queryByRole('alert')).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: UPLOAD_ACTION }))
    expect(onUpload).toHaveBeenCalledTimes(1)
  })

  it('usa botones de verdad, no <main>, y no expone datos internos', async () => {
    const { container } = renderPortada([PENDING])

    expect(container.firstElementChild?.tagName).toBe('SECTION')
    expect(screen.queryByRole('main')).toBeNull()
    await screen.findByText(PENDING.nombre)
    expect(screen.queryByText(PENDING.documento_id)).toBeNull()
    expect(screen.queryByText(PENDING.creado_en)).toBeNull()
    expect(
      screen.getByRole('button', { name: CONVERSATION_ACTION }),
    ).toBeDefined()
  })
})
