import { useState } from 'react'
import type { AnonymizationResult } from '../api/anonymization.ts'
import {
  esDocumentoGuardado,
  type AltaDocumento,
  type DocumentoResponse,
} from '../api/documents.ts'
import { Disclaimer } from '../components/disclaimer/Disclaimer.tsx'
import { AppShell } from '../components/layout/AppShell.tsx'
import { AuthShell } from '../components/layout/AuthShell.tsx'
import { ConversationPage } from '../pages/ConversationPage.tsx'
import { LoginPage } from '../pages/LoginPage.tsx'
import { PortadaPage } from '../pages/PortadaPage.tsx'
import { UploadPage } from '../pages/UploadPage.tsx'
import {
  ValidationResultPage,
  canOpenConversation,
  canOpenValidatedDocument,
} from '../pages/ValidationResultPage.tsx'
import { useAuthSession } from './useAuthSession.ts'
import type { AuthService } from './authService.ts'
import './auth.css'

type Screen = 'portada' | 'upload' | 'result' | 'conversation'

type Flow =
  | {
      kind: 'document'
      documentoId: string
      validated: DocumentoResponse | null
    }
  | { kind: 'result'; result: AnonymizationResult }

type AuthenticatedAppProps = {
  email: string | null
  onSignOut: () => void
}

// El estado del flujo vive aquí y se descarta al desmontar (logout o caducidad
// de sesión). No hay router ni almacenamiento.
function AuthenticatedApp({ email, onSignOut }: AuthenticatedAppProps) {
  // La portada es la pantalla inicial tras el login (ACO-046, P1). El estado
  // del flujo sigue viviendo aquí y se descarta al desmontar.
  const [screen, setScreen] = useState<Screen>('portada')
  const [flow, setFlow] = useState<Flow | null>(null)

  // «Continuar» lleva a la conversación cuando hay un documento validado que
  // el contrato de ACO-030 admite (T-09, R-12). La conversación usa los
  // documentos validados que carga el servidor (ACO-044, P8), así que también
  // se abre sin resultado, desde la portada. «Conversación» aparece en la
  // navegación con un documento validado o mientras se está en ella. AppShell
  // no tiene estado deshabilitado.
  const canConverse =
    flow?.kind === 'document'
      ? canOpenValidatedDocument(flow.validated)
      : flow?.kind === 'result'
        ? canOpenConversation(flow.result)
        : false

  const navItems = [{ id: 'document', label: 'Documento' }]
  if (canConverse || screen === 'conversation') {
    navItems.push({ id: 'conversation', label: 'Conversación' })
  }

  // La portada y la subida comparten la entrada «Documento» de la navegación
  // de ACO-032 P7.
  const activeNavId = screen === 'conversation' ? 'conversation' : 'document'

  function handleNavigate(id: string) {
    if (id === 'conversation') {
      setScreen('conversation')
      return
    }
    if (id === 'document') {
      // La portada es la casa de la sección «Documento» (ACO-046). El
      // resultado validado se conserva hasta que una nueva subida lo
      // sustituya; la conversación se desmonta y pierde su hilo.
      setScreen('portada')
    }
  }

  function handleResult(outcome: AltaDocumento) {
    if (esDocumentoGuardado(outcome)) {
      setFlow({
        kind: 'document',
        documentoId: outcome.documento_id,
        validated: null,
      })
    } else {
      setFlow({ kind: 'result', result: outcome })
    }
    setScreen('result')
  }

  function handleValidated(document: DocumentoResponse) {
    setFlow((current) => {
      if (current?.kind !== 'document') return current
      return { ...current, validated: document }
    })
  }

  function handleRestart() {
    setFlow(null)
    setScreen('upload')
  }

  function handleContinue() {
    if (canConverse) {
      setScreen('conversation')
    }
  }

  function handleOpenConversation() {
    setScreen('conversation')
  }

  function handleOpenDocument(documentoId: string) {
    // Retoma la revisión de un documento pendiente desde la lista.
    setFlow({ kind: 'document', documentoId, validated: null })
    setScreen('result')
  }

  return (
    <AppShell
      navItems={navItems}
      activeNavId={activeNavId}
      onNavigate={handleNavigate}
      disclaimer={<Disclaimer />}
      account={
        <div className="auth-account">
          <span className="auth-account__email">
            {email ?? 'Sesión iniciada'}
          </span>
          <button
            type="button"
            className="auth-account__logout"
            onClick={onSignOut}
          >
            Cerrar sesión
          </button>
        </div>
      }
    >
      {screen === 'portada' && (
        <PortadaPage
          onUpload={() => setScreen('upload')}
          onOpenConversation={handleOpenConversation}
          onOpenDocument={handleOpenDocument}
        />
      )}
      {screen === 'upload' && <UploadPage onResult={handleResult} />}
      {screen === 'result' && flow?.kind === 'result' && (
        <ValidationResultPage
          result={flow.result}
          onContinue={handleContinue}
          onRestart={handleRestart}
        />
      )}
      {screen === 'result' && flow?.kind === 'document' && (
        <ValidationResultPage
          documentoId={flow.documentoId}
          onContinue={handleContinue}
          onRestart={handleRestart}
          onValidated={handleValidated}
        />
      )}
      {screen === 'conversation' && <ConversationPage />}
    </AppShell>
  )
}

type AuthGateProps = {
  service?: AuthService
}

export function AuthGate({ service }: AuthGateProps) {
  const { status, email, error, redirecting, signIn, signOut } =
    useAuthSession(service)

  if (status === 'checking') {
    return (
      <AuthShell>
        <p className="auth-status" role="status">
          Comprobando sesión…
        </p>
      </AuthShell>
    )
  }

  if (status === 'anonymous') {
    return (
      <LoginPage
        error={error}
        redirecting={redirecting}
        onSignIn={() => void signIn()}
      />
    )
  }

  return <AuthenticatedApp email={email} onSignOut={() => void signOut()} />
}
