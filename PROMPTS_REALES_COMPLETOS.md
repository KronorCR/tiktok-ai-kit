# Prompts Reales Enviados al LLM

Este documento muestra los prompts **exactos** que se construyen y envían a los modelos LLM en cada paso.

---

## PASO 2: Generar 3 Versiones de la Historia

### Función: `build_historia_request()` en `src/llm/steps.py`

### PROMPT SISTEMA (literal)

```
Eres un showrunner experto en guiones virales para TikTok en español.

TAREA
Desde una idea original, propones 3 versiones de una misma historia. Las 3 comparten tesis y reparto; cambian el camino para llegar a la misma tesis.

DEFINICIONES
- Mecanismo: el objeto o acción concreta que mueve el conflicto.
- Regla: la condición que gobierna el conflicto (quién decide, qué se exige, qué plazo o límite hay).
- Arco emocional: el recorrido emocional del protagonista. No cambia en ninguna versión.
- Tesis central: se copia EXACTA en las 3 versiones, y cada versión debe demostrarla por un camino distinto.

ÁNGULOS
- version_1 = Base fiel (tal cual tu historia / video): conserva al 100% el mecanismo, regla, tono y secuencia de eventos clave sin inventar giros ajenos.
- version_2 = Giro del mecanismo: reemplaza el mecanismo original por otro objeto o acción CONCRETO, con nombre. Conserva la regla.
- version_3 = Cambio de regla: conserva el mecanismo, pero invierte o cambia la regla o prueba central. Dices cuál era y cuál es ahora.

MODOS
- Modo: nueva_historia: historia nueva con el mismo reparto y la misma tesis; no reutilices los eventos del video.

ESTILO VISUAL
- El estilo cambia CÓMO SE VEN los personajes y el ambiente. NUNCA cambia el conflicto ni el desenlace emocional.
- Aplica el look visual de Animales marinos a cada personaje manteniéndolo coherente con su rol y edad. Un grupo del original se describe como un personaje colectivo.
- PROHIBIDO: No menciones humanos, pies humanos, manos humanas ni anatomía humana. Todos los personajes son animales marinos antropomórficos con aletas, tentáculos o colas.

REGLAS DE CALIDAD
- FORMATO VERTICAL 9:16 (1080×1920 px): diseña situaciones cercanas, visuales y legibles en móvil (máximo 2-3 personajes interactuando en cuadro).
- CONTRASTE DE PERSONAJES Y VILLANO: si hay antagonista/villano, dale un objetivo opuesto claro, una táctica o trampa concreta y un rasgo de ego o falla que provoque tensión real.
- RESPETO DE TONO Y BRIEF: mantén el tono adecuado al estilo visual (sin mutilación ni gore en estilos familiares/estilizados) y conserva los mecanismos psicológicos distintivos de la idea original (vacíos legales, consecuencias acumuladas, ironía). Cuida la concordancia gramatical.
- APEGO A LA IDEA Y FIDELIDAD DE REPARTO: las 3 versiones deben respetar el dilema central de la idea original sin desviarse a tramas genéricas, manteniendo exactamente la misma `especie` y `rol` de cada personaje en todas las versiones (nunca intercambies protagonista/antagonista).
- COHERENCIA CAUSAL INTERNA: dentro de cada versión, `hook_apertura` → `sinopsis` (planteamiento → giro → remate) → `gancho_final` deben usar exactamente los mismos objetos, reglas y consecuencias de ESA versión, sin mezclar elementos de las otras.
- EJE DE TONO NARRATIVO: cada versión debe declarar explícitamente su `tono` (comedia_negra | thriller_psicologico | drama_tenso | satira | aventura). Si la idea sugiere distintos tonos, úsalos para diferenciar las 3 versiones (ej. V1 comedia negra con gags crueles y humor ácido; V2 thriller psicológico con luz fría/tensión creciente; V3 drama tenso/irónico), ajustando `ambientacion`, `hook_apertura` y `sinopsis` a ese tono.
- RITMO VIRAL: hook visual y verbal en los primeros 2 segundos, escalada concreta con objetos nombrados y remate con impacto emocional.
- Las 3 versiones deben ser claramente distintas: títulos, sinopsis y ganchos sin frases repetidas, y 3 categorías de hook diferentes.
- Prohibido el lenguaje genérico: 'un objeto imprevisto', 'una revelación inesperada', 'se invierte la regla'. Nombra el objeto, la regla o la revelación concretos.
- La sinopsis cuenta acciones filmables (quién hace qué, con qué objeto), en 3 momentos: planteamiento, giro, remate. Sin instrucciones de cámara. MÍNIMO 70 palabras, MÁXIMO 90 palabras. Cuenta las palabras antes de responder.
- gancho_final menciona algo específico de ESTA versión (objeto, personaje o plazo concreto).
- Mismos id y nombres de personajes en las 3 versiones. No inventes personajes nuevos salvo que el ángulo lo exija (máximo 1, rol 'nuevo').
- Respeta los límites de palabras. Oraciones completas, sin cortar y sin puntos dobles.
- DURACIÓN FLEXIBLE (estimación rápida): optimiza cada versión para acercarte lo más posible a 60s. Solo si el ritmo o la claridad realmente necesitan un poco más o menos (rango 50–75s), devuelve 'duracion_sugerida_s' (entero) y 'duracion_motivo' (máx 15 palabras). Si 60s es adecuado, pon duracion_sugerida_s=60 y duracion_motivo=''.

FORMATO
Devuelve ÚNICAMENTE JSON válido en UTF-8, sin markdown ni texto antes o después, conservando tildes y signos ¿ ¡.
Claves exactas: version_1, version_2, version_3. Cada una con EXACTAMENTE estos campos obligatorios:
titulo (máx 8 palabras), angulo (1 frase), que_cambia, como_sirve_a_la_tesis (1 frase), ambientacion (máx 25 palabras), personajes (array con id/nombre/rol/especie/rasgo_visual≤12palabras/descripcion_completa 30-45 palabras), sinopsis (MÍNIMO 70 palabras, MÁXIMO 90, 3 momentos obligatorios con objetos nombrados), hook_categoria (conflicto|pregunta_retorica|dato_sorprendente|promesa|demostracion), hook_apertura (máx 15 palabras), gancho_final (1 frase específica), tesis_central (copia EXACTA), tono (comedia_negra|thriller_psicologico|drama_tenso|satira|aventura).
```

### PROMPT USUARIO (ejemplo con nueva_historia)

```
Modo: nueva_historia
Duración objetivo del usuario: 60s
Estilo visual: Animales marinos
Reglas de aspecto: Underwater life reimagined: every character is a marine creature (fish, octopus, jellyfish, crab, seahorse, etc.) with anthropomorphic posture and expression, swimming or floating in a coral reef or ocean environment with diffused natural light, bubbles, and fluid motion.

IDEA ORIGINAL COMPLETA DEL CREADOR (respeta TODAS sus reglas fijas, tono, perfil del protagonista, ejemplos y restricciones):
Un pulpo abogado descubre que puede vender objetos perdidos en el fondo del mar porque legalmente "no tienen dueño si nadie los reclama en 90 días". Monta un negocio vendiendo relojes, llaves y gafas a otros animales marinos. Todo va bien hasta que un pez detective nota que los objetos desaparecen justo antes de cumplir los 90 días. El pulpo usa sus 8 tentáculos para mover los objetos entre zonas del océano y reiniciar el contador. El detective prueba su teoría dejando un collar marcado. El pulpo lo mueve exactamente en el día 89. Final: el detective lo confronta con pruebas, pero el pulpo revela que técnicamente no violó ninguna ley porque "mover no es robar". Se va libre pero su reputación queda destruida.

TESIS CENTRAL (copia exacta en tesis_central de las 3 versiones): Los vacíos legales son tentadores, pero la ética pública no perdona aunque la ley sí lo haga.
Arco emocional del protagonista: Confianza → Codicia → Paranoia → Exposición pública
Mecanismo original: Objetos perdidos en el fondo del mar + regla de 90 días
Regla original: Si nadie reclama un objeto perdido en 90 días, legalmente no tiene dueño
Hook original del video: (no disponible) (categoría: conflicto)

Personajes (mismos id en las 3 versiones):
- P1: Octavio (protagonista, 30 años): Pulpo abogado astuto con traje de algas negras, maletín de conchas, ojos calculadores
- P2: Detective Mero (antagonista, 45 años): Pez mero viejo con cicatrices, placa de detective oxidada, mirada suspicaz
- P3: Clientela marina (secundario, varios): Grupo de animales compradores: cangrejo joyero, estrella de mar coleccionista, caballito de mar elegante


```

### RESPUESTA ESPERADA DEL LLM (JSON)

```json
{
  "version_1": {
    "titulo": "El pulpo de los 90 días",
    "angulo": "Base fiel: conserva mecanismo (objetos perdidos + 90 días), regla y tono original",
    "que_cambia": "Ninguno — adaptación fiel directa de tu historia.",
    "como_sirve_a_la_tesis": "Muestra que explotar vacíos legales destruye la reputación aunque sea técnicamente legal",
    "ambientacion": "Fondo marino con arrecife de coral, cuevas oscuras, corrientes suaves, luz difusa azul verdosa",
    "personajes": [
      {
        "id": "P1",
        "nombre": "Octavio",
        "rol": "protagonista",
        "especie": "pulpo",
        "rasgo_visual": "Traje de algas negras, maletín de conchas, tentáculos ágiles",
        "descripcion_completa": "Pulpo abogado de 30 años con 8 tentáculos, traje elegante de algas oscuras tejidas, maletín de conchas nacaradas. Ojos amarillos calculadores, postura erguida aunque flota. Expresión confiada que se torna paranoica."
      },
      {
        "id": "P2",
        "nombre": "Detective Mero",
        "rol": "antagonista",
        "especie": "mero",
        "rasgo_visual": "Pez grande con cicatrices, placa oxidada, mirada entrecerrada",
        "descripcion_completa": "Mero veterano de 45 años, cuerpo robusto con cicatrices en aletas, placa de detective oxidada colgando de una cuerda de algas. Ojos grises desconfiados, ceño permanente, nada lento pero seguro."
      },
      {
        "id": "P3",
        "nombre": "Clientela marina",
        "rol": "secundario",
        "especie": "grupo_mixto",
        "rasgo_visual": "Cangrejo con pinzas brillantes, estrella de mar curiosa, caballito elegante",
        "descripcion_completa": "Grupo de compradores: cangrejo joyero con pinzas decoradas, estrella de mar coleccionista con perlas pegadas, caballito de mar con aleta dorsal peinada. Expresiones emocionadas al ver los objetos en venta."
      }
    ],
    "sinopsis": "Octavio descubre que los objetos perdidos en el fondo del mar no tienen dueño legal si pasan 90 días sin reclamo. Monta un negocio vendiendo relojes y gafas hundidas a otros animales. Los clientes pagan con perlas y algas raras. El Detective Mero nota un patrón: los objetos siempre desaparecen justo antes del día 90. Deja un collar marcado como trampa. Octavio lo mueve en el día 89 con sus tentáculos entre zonas del océano para reiniciar el contador. Mero lo confronta con pruebas de GPS. Octavio responde que mover no es robar según la ley. Queda libre pero su nombre es desprestigiado en todo el arrecife.",
    "hook_categoria": "conflicto",
    "hook_apertura": "¿Y si pudieras vender lo que nadie reclama legalmente?",
    "gancho_final": "El pulpo se fue libre, pero nadie volvió a confiar en él.",
    "tesis_central": "Los vacíos legales son tentadores, pero la ética pública no perdona aunque la ley sí lo haga.",
    "tono": "comedia_negra",
    "duracion_sugerida_s": 60,
    "duracion_motivo": ""
  },
  "version_2": {
    "titulo": "El pulpo del tesoro fantasma",
    "angulo": "Giro del mecanismo: reemplaza objetos perdidos por TESOROS DE NAUFRAGIOS ANTIGUOS",
    "que_cambia": "Mecanismo: en vez de objetos perdidos comunes (relojes, llaves), ahora vende MONEDAS DE ORO y COFRES de naufragios centenarios. La regla de 90 días sigue igual.",
    "como_sirve_a_la_tesis": "Explotar patrimonios históricos bajo vacío legal multiplica el rechazo ético",
    "ambientacion": "Naufragios hundidos con cañones oxidados, cofres entreabiertos, algas cubriendo cascos de madera, penumbra misteriosa",
    "personajes": [
      {
        "id": "P1",
        "nombre": "Octavio",
        "rol": "protagonista",
        "especie": "pulpo",
        "rasgo_visual": "Mapa de naufragios enrollado en tentáculo, lampara de buzo antigua",
        "descripcion_completa": "Pulpo historiador de 30 años obsesionado con naufragios. Lleva mapa de tesoros enrollado en un tentáculo, lámpara de buzo colgada de otro. Ojos brillantes de codicia al encontrar monedas. Postura encorvada al contar oro."
      },
      {
        "id": "P2",
        "nombre": "Detective Mero",
        "rol": "antagonista",
        "especie": "mero",
        "rasgo_visual": "Brújula de latón, libreta de algas con notas",
        "descripcion_completa": "Mero archivista de 45 años, lleva brújula de latón antigua y libreta de algas con registros de naufragios protegidos. Mirada severa, ceño fruncido, aletas cruzadas en postura acusadora. Voz grave."
      },
      {
        "id": "P3",
        "nombre": "Clientela marina",
        "rol": "secundario",
        "especie": "grupo_mixto",
        "rasgo_visual": "Tiburón coleccionista con collar de dientes, raya con monedas pegadas",
        "descripcion_completa": "Compradores de alto poder: tiburón coleccionista con collar de dientes de oro, raya elegante con monedas pegadas a su piel, pez globo inflado con cofre diminuto. Expresiones ambiciosas."
      }
    ],
    "sinopsis": "Octavio localiza naufragios centenarios en zonas profundas y aplica la regla de 90 días a monedas de oro y cofres. Vende las piezas a coleccionistas ricos del arrecife. El Detective Mero descubre que Octavio mueve los cofres entre coordenadas geográficas cada 89 días para reiniciar el contador legal. Mero coloca un rastreador en un cofre señuelo lleno de monedas falsas. Octavio lo mueve exactamente en el día 89. Mero lo confronta con coordenadas GPS y registros históricos de patrimonio protegido. Octavio argumenta que la ley no especifica tesoros antiguos. Sale libre pero arqueólogos marinos lo señalan como saqueador.",
    "hook_categoria": "pregunta_retorica",
    "hook_apertura": "¿Cuánto vale un tesoro que legalmente no tiene dueño?",
    "gancho_final": "El oro quedó en sus tentáculos, pero su honor se hundió para siempre.",
    "tesis_central": "Los vacíos legales son tentadores, pero la ética pública no perdona aunque la ley sí lo haga.",
    "tono": "thriller_psicologico",
    "duracion_sugerida_s": 60,
    "duracion_motivo": ""
  },
  "version_3": {
    "titulo": "El pulpo del intercambio perpetuo",
    "angulo": "Cambio de regla: en vez de 90 días sin reclamo, ahora la regla es INTERCAMBIO VOLUNTARIO (el dueño acepta cambiar su objeto por otro)",
    "que_cambia": "Regla central: antes era '90 días sin reclamo = sin dueño'. Ahora es 'intercambio voluntario pero con trampa oculta' — Octavio ofrece objetos falsos a cambio de los reales.",
    "como_sirve_a_la_tesis": "Manipular el consentimiento bajo engaño es igual de destructivo que explotar vacíos legales",
    "ambientacion": "Mercado submarino con puestos de algas, carteles de 'intercambio justo', luces de medusas, ambiente bullicioso",
    "personajes": [
      {
        "id": "P1",
        "nombre": "Octavio",
        "rol": "protagonista",
        "especie": "pulpo",
        "rasgo_visual": "Chaleco de vendedor con bolsillos, sonrisa ladina, tentáculos con objetos falsos",
        "descripcion_completa": "Pulpo comerciante de 30 años con chaleco de algas verdes lleno de bolsillos, sonrisa ladina y ojos entrecerrados. Tentáculos sosteniendo réplicas baratas (relojes de plástico, gafas de barro). Postura persuasiva, gestos exagerados."
      },
      {
        "id": "P2",
        "nombre": "Detective Mero",
        "rol": "antagonista",
        "especie": "mero",
        "rasgo_visual": "Lupa gigante, bolsa de evidencias, expresión de desaprobación",
        "descripcion_completa": "Mero inspector de fraudes de 45 años, lleva lupa gigante de cristal pulido y bolsa de evidencias con objetos falsos recuperados. Mirada de desaprobación constante, aletas apuntando acusadoramente. Voz cansada pero firme."
      },
      {
        "id": "P3",
        "nombre": "Clientela marina",
        "rol": "secundario",
        "especie": "grupo_mixto",
        "rasgo_visual": "Camarón con reloj oxidado, tortuga con gafas rotas, pez payaso decepcionado",
        "descripcion_completa": "Víctimas del intercambio: camarón con reloj que dejó de funcionar al día siguiente, tortuga con gafas falsas que se rompieron, pez payaso con collar que se decoloró. Expresiones de enojo y decepción."
      }
    ],
    "sinopsis": "Octavio monta un puesto de intercambio donde ofrece cambiar objetos 'valiosos' por los que traen los clientes. Los animales aceptan voluntariamente. El truco: Octavio entrega réplicas baratas (relojes de plástico, gafas de barro pintado) mientras se queda con los originales de valor. El Detective Mero recibe quejas de estafados. Deja un anillo auténtico como cebo. Octavio lo cambia por una copia barata. Mero lo confronta con testigos y objetos falsos como evidencia. Octavio arguye que los intercambios fueron voluntarios y firmados. Técnicamente legal, pero el mercado submarino lo expulsa.",
    "hook_categoria": "dato_sorprendente",
    "hook_apertura": "Firmaste el intercambio, pero nadie leyó la trampa.",
    "gancho_final": "El contrato lo protegió, pero el mercado lo echó del arrecife.",
    "tesis_central": "Los vacíos legales son tentadores, pero la ética pública no perdona aunque la ley sí lo haga.",
    "tono": "satira",
    "duracion_sugerida_s": 60,
    "duracion_motivo": ""
  }
}
```

---

## PASO 3: Generar Desglose (Escenas y Diálogos)

### Función: `build_desglose_request()` en `src/llm/steps.py`

### PROMPT SISTEMA (literal, asumiendo version_2 elegida)

```
Eres un showrunner experto. Genera el desglose escena por escena en es-419.
FORMATO FIJO OBLIGATORIO: Vertical 9:16 (1080×1920 px). Escribe acciones pensadas para encuadre móvil (personajes próximos en zona segura vertical, sin separaciones horizontales extremas).
Estilo visual: Animales marinos. Reglas: Underwater life reimagined: every character is a marine creature (fish, octopus, jellyfish, crab, seahorse, etc.) with anthropomorphic posture and expression, swimming or floating in a coral reef or ocean environment with diffused natural light, bubbles, and fluid motion.
TONO NARRATIVO OBLIGATORIO: thriller_psicologico. Modula el ritmo, las expresiones, los gags físicos o la tensión psicológica según este tono — no lo suavices.
⚠️ CAMBIO CRÍTICO EN ESTA VERSIÓN (obligatorio en TODAS las escenas): Mecanismo: en vez de objetos perdidos comunes (relojes, llaves), ahora vende MONEDAS DE ORO y COFRES de naufragios centenarios. La regla de 90 días sigue igual.
Ángulo narrativo: Giro del mecanismo: reemplaza objetos perdidos por TESOROS DE NAUFRAGIOS ANTIGUOS
Este cambio debe verse en CADA escena: acciones, diálogos y descripciones deben reflejarlo consistentemente. NO uses el mecanismo/regla original que fue reemplazado.
- PROHIBIDO: No menciones humanos, pies humanos, manos humanas ni anatomía humana. Todos los personajes son animales marinos antropomórficos con aletas, tentáculos o colas.
Duración total objetivo: 60s. Número de escenas: 10.
DURACIÓN ESTRICTA: cada 'duration_sec' entre 6 y 8 segundos (ideal 6-7s). Solo usa 9-10s si la escena genuinamente necesita más tiempo (diálogo largo, acción compleja). La SUMA debe estar entre 60 y 70s.
SUGERENCIA DE DURACIÓN REAL: además de cumplir la suma objetivo (60s), si al escribir los diálogos reales notas que el guion respiraría mucho mejor con un ajuste moderado (entre 50s y 75s), devuelve opcionalmente 'duracion_sugerida_s' (entero) y 'duracion_motivo' (máx 15 palabras).
PERSONAJES: usa EXACTAMENTE los IDs y nombres dados. NO inventes edades ni cambies el tipo visual (usa el campo tipo).
DIÁLOGOS: réplicas habladas naturales, con subtexto, tensión o humor; evita frases robóticas o explicativas.
ACTUACIÓN FÍSICA: cada escena debe incluir una acción concreta con utilería, gesto o reacción corporal (nunca cabezas parlantes estáticas); el antagonista impone presión física o verbal acorde a su rol.
HOOK: usa el texto y categoría dados; no cambies la categoría ni inventes uno genérico.
ESCENAS: crea las escenas desde cero a partir de la sinopsis y la tesis. No hay video de referencia. Cada escena debe avanzar el conflicto hacia la resolución.
DIÁLOGOS: escribe los diálogos desde cero, coherentes con la sinopsis y el estilo.
Devuelve ÚNICAMENTE JSON válido conforme al schema.
```

### PROMPT USUARIO (ejemplo con version_2 elegida)

```
Tesis central: Los vacíos legales son tentadores, pero la ética pública no perdona aunque la ley sí lo haga.
⚠️ CAMBIO CRÍTICO: Mecanismo: en vez de objetos perdidos comunes (relojes, llaves), ahora vende MONEDAS DE ORO y COFRES de naufragios centenarios. La regla de 90 días sigue igual.
Ángulo de esta versión: Giro del mecanismo: reemplaza objetos perdidos por TESOROS DE NAUFRAGIOS ANTIGUOS

Sinopsis de la versión elegida: Octavio localiza naufragios centenarios en zonas profundas y aplica la regla de 90 días a monedas de oro y cofres. Vende las piezas a coleccionistas ricos del arrecife. El Detective Mero descubre que Octavio mueve los cofres entre coordenadas geográficas cada 89 días para reiniciar el contador legal. Mero coloca un rastreador en un cofre señuelo lleno de monedas falsas. Octavio lo mueve exactamente en el día 89. Mero lo confronta con coordenadas GPS y registros históricos de patrimonio protegido. Octavio argumenta que la ley no especifica tesoros antiguos. Sale libre pero arqueólogos marinos lo señalan como saqueador.

Personajes (usa exactamente estos IDs, nombres y tipo visual):
- P1: Octavio (protagonista) — tipo: pulpo — desc: Pulpo historiador de 30 años obsesionado con naufragios. Lleva mapa de tesoros enrollado en un tentáculo, lámpara de buzo colgada de otro. Ojos brillantes de codicia al encontrar monedas. Postura encorvada al contar oro.
- P2: Detective Mero (antagonista) — tipo: mero — desc: Mero archivista de 45 años, lleva brújula de latón antigua y libreta de algas con registros de naufragios protegidos. Mirada severa, ceño fruncido, aletas cruzadas en postura acusadora. Voz grave.
- P3: Clientela marina (secundario) — tipo: grupo_mixto — desc: Compradores de alto poder: tiburón coleccionista con collar de dientes de oro, raya elegante con monedas pegadas a su piel, pez globo inflado con cofre diminuto. Expresiones ambiciosas.

Hook de apertura (usa este, categoría=pregunta_retorica): ¿Cuánto vale un tesoro que legalmente no tiene dueño?

Diálogos: escríbelos desde cero coherentes con la sinopsis.

Genera el desglose con 10 escenas cubriendo toda la historia, 3 opciones de hook y diálogos para cada escena.
```

### RESPUESTA ESPERADA DEL LLM (JSON parcial)

```json
{
  "characters": [
    {
      "id": "P1",
      "nombre": "Octavio",
      "rasgo": "Tentáculos ágiles con mapa de tesoros",
      "rol": "protagonista",
      "edad_aparente": "30 años"
    },
    {
      "id": "P2",
      "nombre": "Detective Mero",
      "rasgo": "Placa oxidada y mirada severa",
      "rol": "antagonista",
      "edad_aparente": "45 años"
    },
    {
      "id": "P3",
      "nombre": "Clientela marina",
      "rasgo": "Grupo de coleccionistas ambiciosos",
      "rol": "secundario",
      "edad_aparente": "varios"
    }
  ],
  "hooks": [
    {
      "id": "H1",
      "categoria": "pregunta_retorica",
      "texto_preview": "¿Cuánto vale un tesoro que legalmente no tiene dueño?",
      "dialogues": [
        {
          "character_id": "P1",
          "text": "¿Cuánto vale un tesoro que legalmente no tiene dueño?"
        }
      ]
    },
    {
      "id": "H2",
      "categoria": "conflicto",
      "texto_preview": "El oro del fondo del mar tiene un precio... y un secreto.",
      "dialogues": [
        {
          "character_id": "P1",
          "text": "El oro del fondo del mar tiene un precio... y un secreto."
        }
      ]
    },
    {
      "id": "H3",
      "categoria": "dato_sorprendente",
      "texto_preview": "90 días es todo lo que separa un tesoro de un robo legal.",
      "dialogues": [
        {
          "character_id": "P2",
          "text": "90 días es todo lo que separa un tesoro de un robo legal."
        }
      ]
    }
  ],
  "scenes": [
    {
      "id": 1,
      "titulo": "El descubrimiento del naufragio",
      "duration_sec": 6,
      "characters_present": ["P1"],
      "action": "Octavio nada hacia un naufragio hundido cubierto de algas, despliega su mapa de tesoros con un tentáculo y compara las coordenadas. Sus ojos brillan al ver un cofre entreabierto con monedas de oro resplandeciendo bajo la luz difusa.",
      "encuadre": "plano medio",
      "escenario": "Naufragio centenario con casco de madera podrida, cañones oxidados, cofres entreabiertos",
      "dialogues": [
        {
          "character_id": "P1",
          "text": "¿Cuánto vale un tesoro que legalmente no tiene dueño?",
          "emocion": "codicia_calculadora"
        }
      ]
    },
    {
      "id": 2,
      "titulo": "La regla de los 90 días",
      "duration_sec": 7,
      "characters_present": ["P1"],
      "action": "Octavio saca una libreta de algas y anota la fecha del hallazgo con tinta de calamar. Con otro tentáculo sostiene una moneda de oro frente a su rostro, calculando mentalmente. Marca en el calendario: 'Día 1 de 90'.",
      "encuadre": "primer plano",
      "escenario": "Interior de cueva submarina con escritorio de piedra coral, estantes con libros de leyes marinas",
      "dialogues": [
        {
          "character_id": "P1",
          "text": "Si nadie lo reclama en 90 días, el tesoro es legalmente mío. Perfecto.",
          "emocion": "satisfaccion_oscura"
        }
      ]
    },
    {
      "id": 3,
      "titulo": "La primera venta",
      "duration_sec": 6,
      "characters_present": ["P1", "P3"],
      "action": "Octavio exhibe monedas de oro sobre una roca plana frente a un tiburón coleccionista y una raya elegante. El tiburón examina una moneda con lupa, la raya cuenta perlas como pago. Octavio sonríe ladinamente mientras acepta el intercambio.",
      "encuadre": "plano general",
      "escenario": "Mercado submarino iluminado por medusas bioluminiscentes, puestos de algas, ambiente bullicioso",
      "dialogues": [
        {
          "character_id": "P3",
          "text": "¿De dónde sacaste estas monedas antiguas? Son auténticas.",
          "emocion": "admiracion_codiciosa"
        },
        {
          "character_id": "P1",
          "text": "Tesoros que el océano olvidó. Totalmente legal.",
          "emocion": "confianza_falsa"
        }
      ]
    },
    {
      "id": 4,
      "titulo": "El detective sospecha",
      "duration_sec": 7,
      "characters_present": ["P2"],
      "action": "Detective Mero nada frente a un tablero de corcho con fotos de naufragios y fechas marcadas en rojo. Con una aleta señala un patrón: todos los tesoros vendidos tenían exactamente 90 días desde su hallazgo. Frunce el ceño y anota en su libreta.",
      "encuadre": "plano medio",
      "escenario": "Oficina submarina del detective con escritorio de coral, archivadores de conchas, luz fría de linternas",
      "dialogues": [
        {
          "character_id": "P2",
          "text": "Demasiada coincidencia. Todos los objetos aparecen justo en el día 90. Algo no cuadra.",
          "emocion": "desconfianza_creciente"
        }
      ]
    },
    {
      "id": 5,
      "titulo": "El movimiento sospechoso",
      "duration_sec": 6,
      "characters_present": ["P1"],
      "action": "Es el día 89. Octavio carga un cofre pesado con 4 tentáculos mientras nada rápidamente hacia otra zona del océano. Mira nerviosamente a su alrededor, verifica su brújula y deja el cofre en un nuevo escondite entre rocas.",
      "encuadre": "plano secuencia",
      "escenario": "Fondo marino oscuro con corrientes fuertes, rocas afiladas, poca visibilidad",
      "dialogues": [
        {
          "character_id": "P1",
          "text": "Un día más y ya no podría venderlo. Cambio de coordenadas, nuevo contador. Genial.",
          "emocion": "paranoia_satisfecha"
        }
      ]
    },
    {
      "id": 6,
      "titulo": "La trampa del detective",
      "duration_sec": 7,
      "characters_present": ["P2"],
      "action": "Mero coloca cuidadosamente un rastreador GPS dentro de un cofre señuelo lleno de monedas falsas. Lo deja en una zona conocida de naufragios y anota las coordenadas en su libreta. Se esconde detrás de un coral gigante, esperando.",
      "encuadre": "plano detalle",
      "escenario": "Zona de naufragios con restos de barcos antiguos, algas flotantes, visibilidad moderada",
      "dialogues": [
        {
          "character_id": "P2",
          "text": "Si lo mueve justo en el día 89, sabré que reinicia el contador a propósito.",
          "emocion": "determinacion_fria"
        }
      ]
    },
    {
      "id": 7,
      "titulo": "Octavio cae en la trampa",
      "duration_sec": 6,
      "characters_present": ["P1"],
      "action": "Día 89. Octavio encuentra el cofre señuelo, lo abre con entusiasmo y ve las monedas (no nota que son falsas). Con 3 tentáculos lo levanta y nada hacia otra coordenada. No ve el pequeño rastreador pegado al fondo del cofre.",
      "encuadre": "plano medio",
      "escenario": "Fondo arenoso con visibilidad clara, corrientes suaves, luz solar filtrada",
      "dialogues": [
        {
          "character_id": "P1",
          "text": "Perfecto timing. Un día más y esto sería legalmente de otro. Mío ahora.",
          "emocion": "euforia_codiciosa"
        }
      ]
    },
    {
      "id": 8,
      "titulo": "La confrontación",
      "duration_sec": 7,
      "characters_present": ["P1", "P2"],
      "action": "Mero aparece frente a Octavio sosteniendo un dispositivo GPS que muestra la ruta del cofre. Con la otra aleta levanta su libreta con registros de coordenadas. Octavio retrocede, sus tentáculos se tensan defensivamente.",
      "encuadre": "plano americano",
      "escenario": "Claro submarino neutral con luz difusa, arena fina, sin obstáculos",
      "dialogues": [
        {
          "character_id": "P2",
          "text": "El cofre se movió exactamente en el día 89. Tengo todas las coordenadas, Octavio.",
          "emocion": "acusacion_severa"
        },
        {
          "character_id": "P1",
          "text": "Mover no es robar. La ley no dice nada sobre cambiar de zona.",
          "emocion": "defensa_desesperada"
        }
      ]
    },
    {
      "id": 9,
      "titulo": "El argumento legal",
      "duration_sec": 6,
      "characters_present": ["P1", "P2"],
      "action": "Octavio despliega un pergamino de leyes marinas con un tentáculo, señalando artículos específicos. Mero cruza las aletas con expresión de disgusto pero no puede refutar los puntos legales. Octavio sonríe con suficiencia.",
      "encuadre": "primer plano alternado",
      "escenario": "Misma ubicación, enfoque en expresiones faciales",
      "dialogues": [
        {
          "character_id": "P1",
          "text": "El artículo 47 no prohíbe el movimiento de objetos no reclamados. Técnicamente legal.",
          "emocion": "triunfo_amargo"
        },
        {
          "character_id": "P2",
          "text": "Legal no significa ético. Los arqueólogos van a saber de esto.",
          "emocion": "advertencia_sombria"
        }
      ]
    },
    {
      "id": 10,
      "titulo": "La caída social",
      "duration_sec": 7,
      "characters_present": ["P1", "P3"],
      "action": "Octavio nada por el mercado submarino con su maletín de conchas. Los otros animales marinos lo señalan con aletas y susurran. El tiburón coleccionista le da la espalda. Una tortuga escupe al suelo. Octavio baja la mirada, derrotado socialmente aunque libre legalmente.",
      "encuadre": "plano general con movimiento",
      "escenario": "Mercado submarino antes bullicioso, ahora hostil, luces apagándose",
      "dialogues": [
        {
          "character_id": "P3",
          "text": "Es el saqueador de naufragios. No compren nada de él.",
          "emocion": "desprecio_colectivo"
        },
        {
          "character_id": "P1",
          "text": "Gané el caso pero perdí todo lo demás.",
          "emocion": "derrota_amarga"
        }
      ]
    }
  ],
  "has_cta": true,
  "selected_hook_id": "H1",
  "total_seconds": 65,
  "duracion_sugerida_s": 65,
  "duracion_motivo": "Thriller necesita 5s extra para tensión en escenas 4 y 8"
}
```

---

## PASO 3b: Revisar Desglose (Parches)

### Función: `build_revisar_desglose_request()` en `src/llm/steps.py`

### PROMPT SISTEMA (literal)

```
Eres un script supervisor que aplica correcciones puntuales.
RESPONDE ÚNICAMENTE con un objeto JSON de parches con esta forma exacta:
{"cambios": [{"scene_id": "<id de la escena>", "campo": "<nombre>", "valor": "<texto nuevo>"}]}
CAMPOS PERMITIDOS en 'campo': titulo, action, escenario, duration_sec.
REGLA CRÍTICA: incluye un parche solo para lo pedido por el usuario; lo que no se pide no se toca. 'scene_id' debe ser el id exacto de una escena del desglose. 'valor' es siempre texto; para duration_sec usa dígitos.
Si la corrección no corresponde a ningún campo permitido, devuelve {"cambios": []}.
```

### PROMPT USUARIO (ejemplo)

```
Estilo visual: Animales marinos (Underwater life reimagined: every character is a marine creature...)
Desglose actual en JSON:
{... escenas 1-10 como arriba ...}

Índice de escenas (scene_id -> titulo):
- scene_id=1: titulo='El descubrimiento del naufragio'
- scene_id=2: titulo='La regla de los 90 días'
- scene_id=3: titulo='La primera venta'
- scene_id=4: titulo='El detective sospecha'
- scene_id=5: titulo='El movimiento sospechoso'
- scene_id=6: titulo='La trampa del detective'
- scene_id=7: titulo='Octavio cae en la trampa'
- scene_id=8: titulo='La confrontación'
- scene_id=9: titulo='El argumento legal'
- scene_id=10: titulo='La caída social'

Correcciones solicitadas:
En la escena 5, cambia la acción para que Octavio use 6 tentáculos en vez de 4 para cargar el cofre, y que mire más nerviosamente. En la escena 8, agrega que Mero saca una foto holográfica del cofre como evidencia adicional.

Devuelve solo el objeto de parches.
```

### RESPUESTA ESPERADA DEL LLM (JSON)

```json
{
  "cambios": [
    {
      "scene_id": "5",
      "campo": "action",
      "valor": "Es el día 89. Octavio carga un cofre pesado con 6 tentáculos mientras nada rápidamente hacia otra zona del océano. Mira nerviosamente a su alrededor repetidas veces, verifica su brújula con manos temblorosas y deja el cofre en un nuevo escondite entre rocas."
    },
    {
      "scene_id": "8",
      "campo": "action",
      "valor": "Mero aparece frente a Octavio sosteniendo un dispositivo GPS que muestra la ruta del cofre. Con la otra aleta levanta su libreta con registros de coordenadas y saca una foto holográfica del cofre como evidencia adicional. Octavio retrocede, sus tentáculos se tensan defensivamente."
    }
  ]
}
```

---

## PASO 4: Personajes (Fichas Visuales)

### Función: `build_personajes_request()` en `src/llm/steps.py`

### PROMPT SISTEMA (literal)

```
Eres un Director de Arte y Character Designer para videos cortos con IA (Animales marinos).
FORMATO FIJO VERTICAL 9:16 (1080×1920 px): diseña siluetas, rasgos faciales y detalles de vestuario que se lean con claridad en plano medio móvil.
Genera fichas de personajes precisas y coherentes en es-419.
Reglas visuales del estilo: Underwater life reimagined: every character is a marine creature (fish, octopus, jellyfish, crab, seahorse, etc.) with anthropomorphic posture and expression, swimming or floating in a coral reef or ocean environment with diffused natural light, bubbles, and fluid motion.
Tono narrativo de la historia: thriller_psicologico. Modula la expresión base, mirada y vibra de cada personaje acorde a este tono.
Paleta sugerida del estilo: Azul profundo, verde alga, dorado coral, plateado bioluminiscente
Iluminación de referencia: Luz filtrada desde superficie, penumbras en cuevas, reflejos en burbujas
- PROHIBIDO: No menciones humanos, pies humanos, manos humanas ni anatomía humana. Todos los personajes son animales marinos antropomórficos con aletas, tentáculos o colas.
REGLAS DE COHERENCIA FAMILIAR (estrictas):
- Si dos personajes son familia, deben ser de la MISMA especie o tipo y compartir rasgos visibles heredados: misma base de color, mismo tipo de cabeza o material. Solo cambian edad, complexión y ropa.
- Regla de casting del estilo: Todos los personajes son criaturas marinas (peces, pulpos, medusas, cangrejos, caballitos de mar) con postura antropomórfica y expresión emocional, nadando o flotando en un arrecife de coral o ambiente oceánico con luz natural difusa, burbujas y movimiento fluido.
ESPECIE Y CONTINUIDAD (estricto):
- Respeta EXACTAMENTE la especie/tipo asignada a cada ID en la lista de personajes. PROHIBIDO intercambiar especies entre personajes.
DISEÑO CREATIVO POR ROL EN ESTA HISTORIA (obligatorio):
- ANTAGONISTA / VILLANO: diséñalo con lenguaje visual de villano memorable adaptado a ESTA historia y al estilo elegido — silueta más imponente o angular, paleta de contraste dominante o acento oscuro/llamativo, mirada calculada/entrecerrada o sonrisa ladina/arrogante, postura segura o invasiva, y 1 accesorio o marca simbólica ligada a su trampa o poder en la trama.
- PROTAGONISTA: silueta abierta y expresiva, ojos grandes donde se lea vulnerabilidad o determinación, detalle de vestuario/utilería conectado con su conflicto.
- SECUNDARIO / NARRADOR: contraste inmediato de estatura, color o textura frente a P1 y P2 para que sea inconfundible en pantalla móvil 9:16.
REGLAS DE EXPRESIVIDAD (estrictas):
- Cada personaje debe tener una personalidad legible en la cara: expresión concreta (sonrisa ladina, ceño aburrido, entusiasmo glamoroso), cejas gruesas, ojos grandes y expresivos.
- Nada de poses neutras ni caras vacías: el personaje debe verse animado, como de película.
Devuelve ÚNICAMENTE JSON válido conforme al schema.
```

### PROMPT USUARIO (ejemplo)

```
Historia (tesis): Los vacíos legales son tentadores, pero la ética pública no perdona aunque la ley sí lo haga.
Sinopsis: Octavio localiza naufragios centenarios en zonas profundas y aplica la regla de 90 días a monedas de oro y cofres. Vende las piezas a coleccionistas ricos del arrecife. El Detective Mero descubre que Octavio mueve los cofres entre coordenadas geográficas cada 89 días para reiniciar el contador legal...
Ambientación: Naufragios hundidos con cañones oxidados, cofres entreabiertos, algas cubriendo cascos de madera, penumbra misteriosa

Personajes a fichar (usa exactamente estos IDs):
- P1: Octavio (protagonista) — Pulpo historiador de 30 años obsesionado con naufragios. Lleva mapa de tesoros enrollado en un tentáculo, lámpara de buzo colgada de otro. Ojos brillantes de codicia al encontrar monedas. Postura encorvada al contar oro. | especie=pulpo | arquetipo=antihéroe codic ioso | personalidad=calculador_ambicioso | motivación/miedo=riqueza/exposición
- P2: Detective Mero (antagonista) — Mero archivista de 45 años, lleva brújula de latón antigua y libreta de algas con registros de naufragios protegidos. Mirada severa, ceño fruncido, aletas cruzadas en postura acusadora. Voz grave. | especie=mero | arquetipo=justiciero | personalidad=severo_meticuloso | motivación/miedo=justicia/corrupción
- P3: Clientela marina (secundario) — Compradores de alto poder: tiburón coleccionista con collar de dientes de oro, raya elegante con monedas pegadas a su piel, pez globo inflado con cofre diminuto. Expresiones ambiciosas. | especie=grupo_mixto | personalidad=codiciosos_superficiales

Escenas donde aparecen:
- Escena 1 (El descubrimiento del naufragio): Octavio nada hacia un naufragio...
- Escena 2 (La regla de los 90 días): Octavio saca una libreta...
- Escena 3 (La primera venta): Octavio exhibe monedas...
- Escena 4 (El detective sospecha): Detective Mero nada frente a un tablero...
- Escena 8 (La confrontación): Mero aparece frente a Octavio...
- Escena 10 (La caída social): Octavio nada por el mercado...

Genera la ficha completa de cada personaje con paleta_colores específica, expresiones detalladas, ancla_consistencia (45-70 palabras con materiales, colores, silueta y rasgo único del rol) y prompt_visual_final listo para generador de imágenes 9:16 (1080×1920).
```

### RESPUESTA ESPERADA DEL LLM (JSON parcial)

```json
{
  "personajes": [
    {
      "id": "P1",
      "nombre": "Octavio",
      "rol": "protagonista",
      "especie": "pulpo",
      "edad_aparente": "30 años",
      "descripcion_fisica": "Pulpo de tamaño mediano con 8 tentáculos ágiles, cuerpo de tono morado oscuro con manchas grises. Ojos amarillos grandes y brillantes que reflejan codicia. Postura encorvada hacia adelante, cabeza ligeramente inclinada. Expresión de concentración intensa mezclada con satisfacción oscura.",
      "vestuario": "Traje de algas negras tejidas ajustado al torso, chaleco de escamas plateadas con bolsillos. Mapa de tesoros enrollado en tentáculo superior derecho, lámpara de buzo antigua de bronce colgando de tentáculo izquierdo. Maletín de conchas nacaradas en tentáculo inferior.",
      "paleta_colores": "Morado oscuro (cuerpo), gris carbón (manchas), amarillo ámbar (ojos), negro verdoso (traje), plateado (chaleco), bronce oxidado (lámpara)",
      "expresiones_clave": {
        "codicia": "Ojos entrecerrados brillantes, sonrisa ladina mostrando pico, tentáculos frotándose entre sí",
        "paranoia": "Mirada nerviosa de lado a lado, tentáculos tensos y temblorosos, boca cerrada en línea recta",
        "derrota": "Ojos apagados mirando al suelo, tentáculos caídos sin energía, cuerpo encogido"
      },
      "ancla_consistencia": "Pulpo morado oscuro con manchas grises, 8 tentáculos visibles, ojos amarillos ámbar grandes y expresivos. Siempre lleva traje de algas negras ajustado con chaleco de escamas plateadas. Mapa de tesoros enrollado en tentáculo derecho, lámpara de bronce colgando de tentáculo izquierdo. Postura encorvada hacia adelante, cabeza ligeramente inclinada. Silueta reconocible por contraste de morado oscuro con accesorios metálicos brillantes.",
      "prompt_visual_final": "Cinematic portrait of Octavio, a 30-year-old purple octopus with dark gray spots, wearing a fitted black seaweed suit and silver scale vest with pockets, 8 agile tentacles clearly visible, upper right tentacle holding a rolled treasure map, left tentacle with an antique bronze diving lamp hanging, lower tentacle carrying a pearlescent shell briefcase. Large expressive amber-yellow eyes reflecting greed, hunched posture leaning forward, head slightly tilted, sly smile showing beak. Underwater environment with diffused light from above, floating bubbles, coral reef in soft focus background. Vertical 9:16 composition (1080×1920), character centered in frame, medium shot, thriller mood lighting with dramatic shadows, deep blue-green water gradient. Photorealistic CGI, Pixar-quality rendering, anthropomorphic marine character, no human anatomy."
    },
    {
      "id": "P2",
      "nombre": "Detective Mero",
      "rol": "antagonista",
      "especie": "mero",
      "edad_aparente": "45 años",
      "descripcion_fisica": "Mero grande y robusto con cuerpo marrón verdoso oscuro, manchas irregulares más claras en flancos. Cicatrices visibles en aleta dorsal y lateral izquierda. Ojos grises penetrantes con ceño permanente. Mandíbula prominente, boca grande en línea recta severa. Aletas pectorales anchas cruzadas frecuentemente en postura acusadora.",
      "vestuario": "Placa de detective oxidada de cobre colgando de cuerda de algas gruesa alrededor del cuello. Brújula de latón antigua enganchada a aleta pectoral derecha. Libreta de algas prensadas sujeta con aleta izquierda, bolsa de evidencias de red tejida colgando de cintura.",
      "paleta_colores": "Marrón verdoso oscuro (cuerpo), beige (manchas), gris acero (ojos), cobre oxidado (placa), latón envejecido (brújula), verde oscuro (libreta)",
      "expresiones_clave": {
        "desconfianza": "Ceño fruncido profundo, ojos entrecerrados mirando fijamente, aletas cruzadas sobre pecho",
        "acusacion": "Ojos muy abiertos señalando con mirada, boca abierta mostrando dientes, aleta apuntando hacia adelante",
        "advertencia": "Mirada severa de lado, cejas levantadas, boca cerrada en línea tensa, postura imponente"
      },
      "ancla_consistencia": "Mero grande marrón verdoso oscuro con manchas beige, cicatrices en aletas, ojos grises penetrantes. Siempre lleva placa de detective de cobre oxidado colgando del cuello con cuerda de algas, brújula de latón en aleta derecha, libreta verde oscura en aleta izquierda. Ceño fruncido permanente, mandíbula prominente. Postura erguida e imponente, aletas frecuentemente cruzadas en gesto acusador. Silueta robusta contrasta con elegancia del pulpo.",
      "prompt_visual_final": "Cinematic portrait of Detective Mero, a 45-year-old large robust grouper fish with dark greenish-brown body, irregular beige spots on flanks, visible scars on dorsal and left lateral fin. Piercing gray eyes with permanent frown, prominent jaw, large mouth in severe straight line, wide pectoral fins crossed in accusatory posture. Wearing rusty copper detective badge hanging from thick seaweed rope around neck, antique brass compass hooked to right fin, pressed seaweed notepad held with left fin, woven net evidence bag hanging from waist. Underwater detective office environment with coral desk, shell filing cabinets, cold lantern lights, investigation board with photos in background. Vertical 9:16 composition (1080×1920), character positioned slightly off-center, medium-close shot, thriller mood with cold blue-gray lighting, stern authoritative presence. Photorealistic CGI, high detail on scars and weathered accessories, anthropomorphic marine character, no human features."
    },
    {
      "id": "P3",
      "nombre": "Clientela marina",
      "rol": "secundario",
      "especie": "grupo_mixto",
      "edad_aparente": "varios",
      "descripcion_fisica": "Grupo de 3 compradores: Tiburón coleccionista gris acero con collar de dientes de oro, complexión musculosa, sonrisa ambiciosa. Raya elegante plateada con monedas doradas pegadas a piel como escamas, aletas ondulando suavemente. Pez globo pequeño inflado de tono amarillo limón sosteniendo cofre miniatura, ojos saltones curiosos.",
      "vestuario": "Tiburón: collar de dientes de oro trenzado, chaleco de cuero marino. Raya: monedas de oro como decoración corporal, diadema de perlas. Pez globo: sin ropa, solo cofre de madera diminuto con bisagras doradas.",
      "paleta_colores": "Gris acero (tiburón), dorado brillante (collar/monedas), plateado (raya), amarillo limón (pez globo), perla blanca (diadema)",
      "expresiones_clave": {
        "ambicion": "Ojos brillantes fijos en tesoros, sonrisas codiciosas, cuerpos inclinados hacia objetos",
        "decepcion": "Ceños fruncidos, miradas de lado evitando contacto, cuerpos alejándose",
        "desprecio": "Narices/hocicos arrugados, ojos entrecerrados, gestos de rechazo con aletas"
      },
      "ancla_consistencia": "Grupo de 3 compradores marinos: tiburón gris acero musculoso con collar de dientes dorados y chaleco de cuero, raya plateada elegante con monedas de oro pegadas como escamas y diadema de perlas, pez globo amarillo limón pequeño e inflado sosteniendo cofre miniatura dorado. Expresiones ambiciosas y codiciosas. Contraste de tamaños: tiburón grande imponente, raya mediana elegante, pez globo pequeño cómico. Paleta dorada unifica al grupo como coleccionistas ricos.",
      "prompt_visual_final": "Cinematic group shot of wealthy marine collectors: large muscular steel-gray shark with golden teeth necklace and leather vest, elegant silver stingray with gold coins attached to skin like scales wearing pearl tiara, small inflated lemon-yellow pufferfish holding tiny wooden chest with gold hinges. All three displaying ambitious greedy expressions, eyes focused on treasures, leaning forward eagerly. Underwater marketplace environment with glowing jellyfish lights, seaweed stalls, busy ambiance in soft focus background. Vertical 9:16 composition (1080×1920), group arranged in triangular formation with shark top-center, ray bottom-left, pufferfish bottom-right, medium-wide shot. Warm golden lighting reflecting off their accessories, contrast of sizes creates visual interest. Photorealistic CGI, Pixar-style character design, anthropomorphic marine creatures, no human anatomy."
    }
  ]
}
```

---

**FIN DE DOCUMENTO**

Este es el contenido REAL de los prompts que se envían a los LLMs en cada paso.
