# CLAUDE.md

## Reglas de desarrollo (obligatorias en todos los proyectos)

Se aplican a todo cambio, también a los bugs y a los arreglos urgentes. Si una regla no se puede cumplir, no se parchea: se para, se explica a Jesús Trejo y decide él.

### 1. Código limpio, nada de espagueti

- Antes de escribir algo nuevo, buscar en el repositorio si ya existe un componente, servicio, función o proceso que lo haga. Si existe, se reutiliza o se amplía.
- No duplicar código, componentes, consultas ni procesos.
- Cada clase, función y componente tiene una sola responsabilidad y un nombre que la explica.
- La lógica de negocio va en su capa. No va en las pantallas, ni en los controladores, ni repartida entre varios sitios.
- No dejar código muerto, comentado o «temporal».
- Se arregla la causa del fallo, no el síntoma.

### 2. Nada de datos en el código

- Los datos de negocio (catálogos, códigos, tarifas, límites, textos legales, correos, listas) van en la base de datos.
- Las direcciones de servicios y los parámetros de cada entorno van en la configuración.
- Las claves y secretos van en un almacén de secretos, como Azure Key Vault. Nunca en el código, ni en los ficheros de configuración del repositorio, ni en los registros.
- No poner excepciones a mano para un cliente, un usuario o un perfil concreto.
- Si falta el sitio donde guardar un dato, primero se crea ahí y después se programa.

### 3. La base de datos es la prioridad

- Primero se diseña el modelo de datos y después el código.
- Modelo normalizado: cada dato se guarda una sola vez. Si por rendimiento hace falta duplicar algo, se justifica y lo aprueba Jesús Trejo.
- Claves primarias y foráneas, restricciones, tipos correctos e índices definidos en la propia base de datos.
- «Sin dato» se guarda como nulo, nunca como cero.
- Las migraciones no borran ni pierden datos.

### 4. API impecables

- Contratos claros y coherentes: nombres, códigos de respuesta y formato de error iguales en toda la API.
- Validar todas las entradas y comprobar permisos y ámbito en el servidor, no solo en la pantalla.
- No devolver nunca datos privados de un cliente o entidad a otro, ni más datos de los necesarios.
- No romper un contrato en uso sin avisar antes y tener un plan de cambio.
- Todo punto de la API está documentado y tiene pruebas, incluidos los casos de error y de falta de permiso.

### 5. Respetar el alcance

- Cada cambio toca solo lo necesario y cumple estas mismas reglas.
- Si aparece código que hay que rehacer fuera del alcance, se avisa y se propone como trabajo aparte. No se rehace por el camino.
- Con una versión congelada solo entran bugs.

### 6. Comprobación antes de cada pull request

Incluir estas respuestas en la descripción del PR:

- [ ] ¿Qué he buscado para no duplicar y qué he reutilizado?
- [ ] ¿Hay algún dato de negocio, clave o excepción escrita en el código? (Tiene que ser que no.)
- [ ] ¿El cambio toca el modelo de datos? ¿Sigue normalizado?
- [ ] ¿Cambia algún contrato de la API?
- [ ] ¿Qué pruebas he añadido o cambiado, y con qué resultado?
- [ ] ¿Queda algo a medias o por debajo de estas reglas? Decirlo claramente.
