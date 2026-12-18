# Cliente de API del frontend (ACO-019)

Contrato de integración para ACO-032 y para cualquier llamada autenticada al
backend desde el frontend.

## Qué hace el cliente

`frontend/src/api/client.ts` exporta `apiRequest`:

```ts
apiRequest<T>(path, init?, { allowedDetails })
```

Antes de cada petición:

1. Llama a `getAccessToken()` de `frontend/src/auth/authService.ts`.
2. Si no hay token, emite `acompas:session-expired`, no llama a `fetch` y lanza
   `SessionExpiredError`.
3. Añade `Authorization: Bearer <token>`, `Accept: application/json`,
   `credentials: 'omit'` y `cache: 'no-store'`.

El token lo obtiene siempre `getAccessToken()`. El componente que llama no debe
leer `sessionStorage`, construir la cabecera `Authorization` ni guardar el token.

## Errores

- `SessionExpiredError`: no había token o el backend devolvió 401. La sesión se
  ha limpiado y la interfaz vuelve al login.
- `ApiError`: error HTTP o de red. Tiene `status` y `detail`.
- `detail` solo conserva los códigos declarados por la petición. Cualquier otro
  código, cuerpo no JSON o error de red se convierte en `request_failed`.

Códigos de autenticación admitidos siempre: `unauthorized`, `forbidden`,
`auth_unavailable`.

Nunca se incluyen en el error el token, sus claims, la cabecera ni el cuerpo
original. Tampoco se escriben en logs.

## Conversación

`frontend/src/api/conversation.ts` ya usa `apiRequest`. `ConversationPage`
recibe `sendConversation` como función por defecto, así que sus envíos quedan
autenticados sin cambiar la página.

## Anonimización (ACO-032)

`frontend/src/api/anonymization.ts` es el envoltorio tipado de
`POST /api/anonymization` (ACO-024). Expone:

```ts
type AnonymizeText = (text: string) => Promise<AnonymizationResult>
```

con `AnonymizationResult` formado por `status` (`validado`, `retenido` o
`ilegible`), `confidence`, `anonymized_text`, `entities_count` y `reason`.
`anonymizeText` usa `apiRequest` con estos códigos permitidos:

```ts
const ANONYMIZATION_ALLOWED_DETAILS = [
  'invalid_request',
  'text_too_long',
  'anonymization_not_configured',
] as const
```

- Un `ApiError` se convierte en `AnonymizationError`, que conserva el `detail`.
- `SessionExpiredError` se propaga sin convertir para que `useAuthSession`
  vuelva al login. Se comprueba antes que `ApiError` porque es su subclase.
- Cualquier otro error se propaga sin convertir.
- La página de subida recibe `anonymize` como prop opcional para inyectar un
  doble en los tests; por defecto usa `anonymizeText`.
- El componente no lee `sessionStorage`, no construye `Authorization` y no
  llama a `fetch` directamente. No hace falta modificar `client.ts`.

## Fichero (ACO-035 y ACO-057)

`anonymizeFile` envía un PDF, JPG, JPEG o PNG a
`POST /api/anonymization/file` como `multipart/form-data`, con el campo `file`
y sin `Content-Type` manual: lo pone el navegador con el boundary.

```ts
type AnonymizeFile = (file: File) => Promise<AnonymizationResult>
```

Declara estos `allowedDetails`:

```ts
const FILE_ALLOWED_DETAILS = [
  'file_too_large',
  'unsupported_format',
  'text_too_long',
  'invalid_request',
  'extraction_not_configured',
  'anonymization_not_configured',
  'anonymization_failed',
] as const
```

`anonymization_failed` se declara por contrato (ACO-035, sección 8.6), pero el
500 llega como `request_failed` porque el cuerpo no es JSON; la pantalla muestra
el mensaje genérico. `anonymization_not_configured` no está en §8.6 y se añade
porque el endpoint de fichero pasa por `_anonymize()` (ACO-057, §3.4).

`UploadPage` elige el endpoint por la extensión: `.txt` se lee, se valida como
UTF-8 y se envía a `anonymizeText` con el límite de 128 KiB y 30 000 caracteres;
`.pdf`, `.jpg`, `.jpeg` y `.png` se envían tal cual con el máximo de 20 000 000
bytes. Otra extensión se rechaza en el cliente con el mensaje del 415. El
servidor decide el formato por la firma; la extensión solo enruta.

Para los errores de conversación, `conversation.ts` declara los códigos de
ACO-030 (`llm_not_configured`, `llm_busy`, `llm_unavailable`, `llm_timeout` y
`llm_error`) y el 409 `no_validated_documents` de ACO-044. Desde ACO-044 la
petición solo lleva `messages`: el servidor carga los documentos validados del
paciente.

## Proxy de desarrollo

El frontend usa rutas relativas `/api/...`. Vite las reenvía al backend:

- ejecución local con `npm run dev`: `http://localhost:8000` por defecto;
- Docker Compose: `API_PROXY_TARGET=http://backend:8000` en el servicio
  `frontend`.

No se configura CORS en el backend: el navegador habla siempre con
`http://localhost:5173`, que es el mismo origen.

## Sesión caducada

`frontend/src/auth/sessionExpiry.ts` emite `acompas:session-expired`.
`useAuthSession` escucha el evento, pasa a `anonymous` una sola vez, muestra
«La sesión ha caducado. Vuelve a iniciar sesión.» y llama a `clearSession()`,
que elimina la sesión local sin redirigir a Keycloak. Un `getUser()` tardío no
puede restaurar la sesión porque el hook invalida su generación.

## Pruebas

Los tests usan Vitest y jsdom. `fetch`, `getAccessToken` y el gestor OIDC se
sustituyen: no se usa red, Keycloak ni el backend real. Los tokens y textos son
sintéticos.
