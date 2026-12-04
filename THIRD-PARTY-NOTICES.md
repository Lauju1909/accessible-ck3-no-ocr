# Componentes de terceros

El código propio de Alfred's Accessible CK3 se distribuye bajo la GNU General Public License, versión 3 ([LICENSE](LICENSE)). El proyecto incluye o utiliza además los componentes siguientes, y cada uno conserva su propia licencia. Los textos completos de las licencias están en la carpeta [LICENSES](LICENSES).

## Tolk

- Archivo: `mod/Tolk.dll` (versión 1.0.0.0, 64 bits), sin modificar.
- Autor: © 2014-2019 Davy Kager.
- Licencia: GNU Lesser General Public License, versión 3 ([LICENSES/LGPL-3.0.txt](LICENSES/LGPL-3.0.txt)), que completa la GNU General Public License, versión 3 ([LICENSES/GPL-3.0.txt](LICENSES/GPL-3.0.txt)).
- Código fuente: <https://github.com/dkager/tolk>.
- Uso: el programa acompañante carga la biblioteca para enviar el texto al lector de pantalla.

## Cliente del controlador de NVDA

- Archivo: `mod/nvdaControllerClient64.dll` (64 bits), sin modificar.
- Autor: © NV Access Limited.
- Licencia: GNU Lesser General Public License, versión 2.1 ([LICENSES/LGPL-2.1.txt](LICENSES/LGPL-2.1.txt)).
- Código fuente: <https://github.com/nvaccess/nvda> (carpeta `extras/controllerClient`).
- Uso: Tolk lo carga para hablar con NVDA.

Las dos bibliotecas se distribuyen como archivos separados y sin cambios: puedes sustituirlas por otra versión compatible. Si necesitas su código fuente exacto y no puedes obtenerlo en las direcciones anteriores, pídelo al autor de este proyecto.

## Crusader Kings III

Crusader Kings III es © Paradox Interactive AB. Este proyecto no está afiliado a Paradox Interactive ni cuenta con su respaldo.

El proyecto **no incluye ni redistribuye archivos del juego**. El mod se genera en el equipo de cada jugador a partir de su propia copia de CK3, y los archivos generados no deben redistribuirse.
