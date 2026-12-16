# ADR-031 — Lista negra de contraseñas en Keycloak

Estado: aprobado

Sustituido por: —

Origen: decisión conjunta #239, abierta el 7 de diciembre de 2026, con el veredicto favorable de L0C84 del 8 de diciembre («sin objeciones») y un plazo de 48 h que vencía el 9 de diciembre de 2026 a las 13:55. La aceptación no espera al vencimiento y este ADR recoge la versión acordada. La decisión recoge la deuda que dejó #72 en el Sprint 1 (PR #71): ACO-012 P5 se aprobó sin lista negra y el riesgo se aceptó por escrito. La implementa ACO-053 (#186), parte #72. Este ADR fija la decisión y su frontera; el realm, el Compose, el montaje, la documentación del realm y la comprobación son de ACO-053, no de esta PR.

Relacionados: ADR-011 (autenticación y autorización; deja fuera la política de contraseñas), ADR-009 y ADR-017 (lista blanca del piloto), ADR-008 (sin datos reales hasta salvaguardas), ADR-029 (rotación y revocación de refresh tokens); ACO-012 (P5, AC-05 y AC-07), ACO-053 (implementación); #72, #73, #122, #186, #235 (CSP, ADR-032) y #239.

## Contexto

Keycloak custodia las contraseñas desde ADR-011. ACO-012 P5 fijó en el Sprint 1 la política `length(12) and notUsername and notEmail`: longitud mínima y prohibición de usar como contraseña el nombre de usuario o el email, sin caducidad, historial ni reglas de composición. #72 aprobó esa política y dejó la lista negra aplazada, con el riesgo escrito: una contraseña común de doce o más caracteres pasa. El ejemplo de la propia Issue, `123456789012`, cumple la política y hoy se acepta.

El estado del repositorio al redactar este ADR es exactamente ese:

- `infra/keycloak/import/acompas-realm.json` fija `"passwordPolicy": "length(12) and notUsername and notEmail"` y nada más.
- `infra/keycloak/README.md`, §«Política de contraseñas», documenta la misma cadena.
- `docs/aco/ACO-012.md` la repite en P5 y en la tabla de ajustes del realm, y AC-05 describe qué acepta y qué rechaza Keycloak.
- `scripts/check-realm.sh` no comprueba la política: hoy no lee `passwordPolicy` ni falla si cambia.
- La CI no levanta Keycloak; las comprobaciones del realm son manuales.

Keycloak 26.8 tiene la lista negra como política integrada (`passwordBlacklist`). La guía de administración de 26.8 describe el mecanismo: fichero de texto UTF-8 con saltos de línea Unix, una contraseña por línea, comparación sin distinguir mayúsculas; el valor de la política es el nombre del fichero; los ficheros se resuelven por defecto en `${kc.home.dir}/data/password-blacklists/` y se pueden reubicar con `--spi-password-policy--password-blacklist--blacklists-path`; el fichero se recarga al modificarse, con una comprobación como máximo cada 60 s (`--spi-password-policy--password-blacklist--check-interval-seconds`), y la escritura debe ser atómica para no leer un fichero a medias; la comprobación usa un filtro Bloom con un 0,01 % de falsos positivos por defecto (`--spi-password-policy--password-blacklist--false-positive-probability`). La misma versión trae `kc.sh tools build-password-denylist`, que precalcula el filtro en un `.bloom` y lo detecta por la extensión.

La guía de 26.8 no documenta `notContainsUsername`, pero el proveedor existe: `NotContainsUsernamePasswordPolicyProviderFactory` está en el código de 26.8 con el identificador `notContainsUsername`, registrado en `META-INF/services/org.keycloak.policy.PasswordPolicyProviderFactory`, y exige que la contraseña no contenga el nombre de usuario, sin distinguir mayúsculas. #239 lo descartó afirmando que no existía; el hecho comprobado es que existe y que la guía no lo documenta. Este ADR no lo adopta: añadirlo no está en la decisión y la política aprobada no lleva ningún requisito más (punto 4). La diferencia se informa en la PR.

El contexto del piloto no cambia con este ADR: entorno local, datos sintéticos, usuarios de lista blanca y TOTP obligatorio (ADR-009, ADR-017). Aun así, la contraseña es la primera barrera y la lista negra es barata y local: no envía ninguna contraseña ni ningún hash a un tercero.

La lista elegida es la de las 100 000 contraseñas más usadas publicada por el NCSC, empaquetada por SecLists. Los datos se han comprobado sobre el fichero del commit `1a7bb91` (19 de noviembre de 2025), que es la deduplicación de esa misma lista («Removed duplicate lines from NCSC 100k passwords wordlist»): 99 840 líneas, 835 538 bytes, UTF-8 con saltos LF, SHA-256 `c2e5696882c603b76bb67a47ee970897e5a76fc4c3f5547abe3d0ca340c576e0`. De las 99 839 entradas —el fichero trae una línea en blanco—, 1 212 tienen doce caracteres o más (1 197 distintas sin distinguir mayúsculas), que es donde la lista aporta algo porque la longitud ya rechaza el resto; entre ellas está `123456789012`, y no está `P@ssw0rd1234`. El paquete de SecLists declara licencia MIT (Copyright (c) 2018 Daniel Miessler). Su `README` no documenta este fichero: el origen NCSC consta en el nombre y en el mensaje del commit, no en una ficha de procedencia.

## Decisión

**1. Lista: las 100 000 contraseñas más usadas del NCSC, empaquetadas por SecLists.** Fichero `100k-most-used-passwords-NCSC.txt`, del commit `1a7bb91` (19 de noviembre de 2025), con las cifras de arriba. Se copia al repositorio en `infra/keycloak/password-blacklists/`. No se descarga nada al construir la imagen ni al arrancar: el fichero viaja versionado y se monta.

**2. Licencia y procedencia, con el aviso de copyright.** La licencia MIT de SecLists exige que el aviso de copyright acompañe a las copias: junto al fichero va el aviso —«MIT License, Copyright (c) 2018 Daniel Miessler»— y el texto de la licencia, o su copia íntegra como `LICENSE`, referenciados desde `infra/keycloak/README.md`. El README anota además la procedencia (publicación del NCSC, paquete de SecLists), la fecha de copia, el commit `1a7bb91` y el SHA-256 completo. El README no puede afirmar que la licencia MIT cubre los datos originales del NCSC: documenta la licencia del paquete, que es lo que consta, y la procedencia; si en el futuro se necesita una licencia del dato original, es otra comprobación y otra decisión.

**3. Mecanismo: la política integrada, sin extensión ni proveedor propio.** El fichero se monta en el contenedor en solo lectura y se añade `passwordBlacklist(...)` a la política del realm. Nada de SPI a medida y nada de llamadas a una API de contraseñas filtradas.

**4. Política resultante, exacta.**

```
length(12) and notUsername and notEmail and passwordBlacklist(100k-most-used-passwords-NCSC.txt)
```

No se añade ningún requisito más: ni historial, ni caducidad, ni longitud mayor, ni complejidad de composición. Eso es otra decisión.

**5. Qué cubre y qué no.** Rechaza cualquier contraseña que figure en la lista, sin distinguir mayúsculas. No detecta variantes con sustituciones (`P@ssw0rd1234` no está en la lista) ni contraseñas filtradas que no aparezcan en ella. Es una barrera contra lo trivial, no contra un ataque dirigido: el bloqueo por intentos de ACO-012 P7 y el resto de #73 van aparte y no se tocan aquí.

**6. Por qué 100 000 y no más ni menos.** La política de longitud ya rechaza las entradas cortas: de las 99 839, 1 212 tienen doce caracteres o más, y entre ellas está `123456789012`, el caso que #72 describe como aceptado hoy. Diez millones de líneas multiplican el peso y el tiempo de carga sin cambiar la naturaleza de la barrera; diez mil dejan fuera parte de esas 1 212. La lista aporta poco y se elige a sabiendas: es barata y cierra el riesgo que quedó por escrito, no convierte la contraseña en una defensa fuerte.

**7. Falsos positivos aceptados.** Con el 0,01 % por defecto, una de cada 10 000 contraseñas no listadas puede rechazarse. Se acepta: el usuario prueba otra y no hay pérdida de seguridad. Bajar la probabilidad exige configuración adicional y una decisión nueva; no se hace ahora.

**8. Usuarios existentes.** La política se aplica al fijar o cambiar la contraseña; no se fuerza el cambio a quien ya la tenga. El realm del piloto se reconstruye desde un volumen nuevo y no contiene usuarios (ACO-012 AC-07); los de desarrollo se recrean. Reconstruir el realm es lo que aplica la política nueva también al realm en marcha.

**9. Montaje: la ruta por defecto o la ruta configurada, pero el fichero tiene que llegar.** El Compose ya monta el volumen `keycloak_data` en `/opt/keycloak/data`, que es el directorio padre de la ruta por defecto. Caben dos formas: colgar `infra/keycloak/password-blacklists` en solo lectura dentro de ese volumen, en `/opt/keycloak/data/password-blacklists`, o dejar el fichero en otra ruta y añadir `--spi-password-policy--password-blacklist--blacklists-path` al `command` del servicio (la guía y el javadoc del código escriben la opción con distinto número de guiones; ACO-053 comprueba la forma real con `--help` antes de fijarla). La elección es de ACO-053 (delegación, punto 12); lo que este ADR fija es que el fichero se lea en solo lectura desde el contenedor y que el valor de la política sea el nombre del fichero. Si el fichero no está en la ruta resuelta, Keycloak no sigue como si nada: lanza `IllegalArgumentException` («Password denylist … not found!») al resolver la política, que es cuando se valida una contraseña. El riesgo silencioso es otro: que el realm no se reconstruya y la política siga sin `passwordBlacklist`, y entonces no hay error porque nadie pide la lista. Por eso la verificación del punto 10 comprueba las dos cosas.

**10. Verificación: la cadena, el fichero y el rechazo real.** `scripts/check-realm.sh` gana la comprobación de `passwordPolicy` y debe fallar si la cadena no lleva `passwordBlacklist(100k-most-used-passwords-NCSC.txt)`. Además, y esto es lo que detecta un fichero que no llega o un nombre que no coincide, ACO-053 prueba el comportamiento: crea o actualiza un usuario temporal con `123456789012` y exige que Keycloak lo rechace. AC-05 de ACO-012 gana ese caso, que hoy pasa. La prueba es manual —la CI no levanta Keycloak— y su resultado se anota en la PR de ACO-053. Las dos comprobaciones cubren fallos distintos: la cadena detecta un realm que no se reconstruyó; la prueba funcional, una lista que no se resuelve.

**11. Actualización de la lista.** La lista queda fija y versionada. Actualizarla es una PR con el fichero nuevo, su SHA-256 y su fecha; nunca automático, ni en la construcción de la imagen ni al arrancar. Una lista que no se actualiza envejece: se revisa cuando el piloto se abra a más usuarios y, mientras tanto, no se actualiza sola.

**12. Delegación acotada a ACO-053.** Puede decidir sin bloquearse, y deja constancia en su PR: (a) si usa la ruta por defecto o `--spi-password-policy--password-blacklist--blacklists-path`; (b) si sirve el `.txt` o un `.bloom` precalculado con `kc.sh tools build-password-denylist`, siempre que la versión de Keycloak lo admita, como la 26.8 hace; (c) la redacción del mensaje de error, si el tema lo permite. No puede cambiar la lista, su licencia, el aviso de copyright ni la política resultante.

## Alternativas consideradas

- **Have I Been Pwned (Pwned Passwords) por API k-anonymity.** Cubre mucho más y se actualiza sola. Descartada: introduce una dependencia externa, tráfico de salida y la disponibilidad de un tercero en cada cambio de contraseña, y el proyecto evita depender de servicios externos para el acceso. Queda como mejora futura, con decisión propia.
- **Extensión de la comunidad con HIBP.** Misma objeción, más el mantenimiento de un proveedor a medida.
- **`rockyou.txt` u otras listas de brechas sin licencia clara.** Descartada: no se puede documentar la licencia, que es requisito de #72.
- **Top 10 000.** Descartada: deja fuera parte de las entradas largas y el ahorro (73 KB frente a 816 KB) es irrelevante en un servidor.
- **Descargar la lista al construir la imagen o al arrancar.** Descartada: rompe la reproducibilidad y añade dependencia de red.
- **Lista propia con palabras del dominio (`acompas`, `paciente`…).** Descartada aquí: se solapa con `notUsername` y no aporta lo que #72 pide. Si se quiere, es otra decisión.
- **SPI o proveedor propio.** Descartada: Keycloak 26.8 ya trae el mecanismo; mantener código propio para esto no aporta.
- **`notContainsUsername`, para rechazar contraseñas que contengan el usuario.** No se adopta: #239 no lo incluyó y la política aprobada no añade requisitos. El proveedor existe en 26.8 y no está documentado en la guía; afirmar que no existe era un error de #239, no un motivo para adoptarlo.

## Consecuencias

- **La política del realm cambia.** ACO-012 P5 y la tabla de ajustes dejan de ser ciertas tal como están: se actualizan en esta PR y citan ADR-031. El realm importado, el README y el Compose cambian en ACO-053, que además verifica el resultado. Hasta que ACO-053 entre, P5 describe lo aprobado y el realm sigue con la política anterior: es la ventana normal entre la decisión y su implementación, y ACO-053 la cierra.
- **AC-05 cambia con la implementación, no con este ADR.** Hoy AC-05 es cierto: Keycloak rechaza esas tres cosas y acepta una contraseña que cumpla P5. Añadir el caso de `123456789012` antes de cambiar el realm lo haría falso. Por eso el caso entra en ACO-053, como pide su ficha.
- **La cobertura efectiva es pequeña y se dice.** 1 212 entradas de doce caracteres o más; el resto de la lista no cambia nada porque la longitud ya lo rechaza. La barrera es contra lo trivial, no contra un ataque dirigido, y así queda escrito.
- **Se acepta un falso positivo ocasional.** Una de cada 10 000 contraseñas no listadas puede rechazarse; el usuario prueba otra.
- **La comprobación del realm gana un caso que hoy no existe.** `scripts/check-realm.sh` no mira la política; sin ese cambio, «la política lleva la lista» no se comprueba y un realm sin reconstruir pasa inadvertido. El hueco queda como fila del registro de seguimientos de esta PR y se arregla en ACO-053.
- **El fichero entra en el repositorio con su licencia.** Son unos 816 KB versionados y un aviso de copyright que debe acompañarlos; no hay dependencia nueva del stack ni descarga en la construcción.
- **La recarga del fichero tarda hasta 60 s.** El fichero se monta en solo lectura y no se edita en caliente; si algún día se actualiza sin reiniciar, la escritura debe ser atómica y la recarga no es inmediata.
- **ADR-011 no se toca.** Este ADR amplía la política que ADR-011 dejó fuera de su decisión; no cambia el flujo OIDC, los clientes ni el resto del realm.

## Fuera de esta decisión

- **Historial, caducidad, longitud y reglas de composición:** fuera de #72 y de esta decisión.
- **#73 (rotación y revocación) y #122 (renovación concurrente):** ADR-029 y ACO-053.
- **Bloqueo por intentos, CAPTCHA y MFA:** ya decididos (ACO-012 P4 y P7) o fuera de alcance.
- **La CSP:** #235, con ADR-032.
- **La ficha, la estimación y el calendario de ACO-053:** la matriz del Documento Operativo del sprint.
- **Cambiar de Keycloak o de versión.**
- **La implementación del realm, el Compose, el README y `check-realm.sh`:** ACO-053 (#186), dentro de lo que fija este ADR.
- **Otras listas** (HIBP, palabras del dominio) y la actualización del contenido de esta: decisiones propias.

## Documentos afectados

- **`docs/aco/ACO-012.md`, P5 y tabla de ajustes del realm:** actualizados en esta PR con la política resultante y la cita de ADR-031. AC-05 no se toca aquí: cambia en ACO-053, cuando el realm lo cumpla y se pruebe.
- **`docs/aco/ACO-053.md`, «Fuera de alcance»:** se precisa que lo excluido son los demás componentes de la política (longitud, `notUsername` y `notEmail`), no la lista negra, que la ficha ya incluye. El cambio va en esta PR.
- **`infra/keycloak/import/acompas-realm.json`, `infra/keycloak/README.md`, `infra/keycloak/password-blacklists/` y `docker-compose.yml`:** ACO-053, con el SHA-256, la procedencia y el aviso de copyright en el README.
- **`scripts/check-realm.sh`:** ACO-053 añade la comprobación de `passwordPolicy` y la prueba funcional del rechazo.
- **Plan de Trabajo §9, registro de ADR:** añadir ADR-031 en la próxima revisión de fuentes. El registro llega a ADR-028; el hueco de 029 en adelante lo lleva la pasada de fuentes #248, que ya nombra este ADR, y la fila abierta en la PR 260. Este ADR no abre fila nueva.
- **Arnés:** se regenera cuando las fuentes recojan el ADR; ninguna fuente oficial cita archivos del arnés.
- **Issue #239:** afirma que `notContainsUsername` no existe en 26.8. El proveedor existe y no se adopta; la Issue se corrigió con un comentario el 8 de diciembre, antes de cerrarla, para que el registro de la decisión no quede con un dato falso.
- **Issue de acciones posteriores al merge:** recoge el registro en el Plan §9, la regeneración del arnés y la fila del Documento Operativo. #239 se cierra con la PR de este ADR.
