# Guía para el referee: preparar las reglas de pesaje (categorías)

Esta guía es para quien carga las categorías de la asociación que organiza la competencia.

## 1. Qué necesita

- La tabla oficial de pesos de **esa** asociación, con su fuente (documento, página web o fecha).
- Saber cómo cuenta la edad esa asociación: **por año de nacimiento** o **años cumplidos**.
- Saber si el torneo es con kimono (`gi`) o sin kimono (`no_gi`), o ambos.

## 2. Cómo preparar la tabla en Excel

Una fila por cada categoría de peso. Columnas (en la primera fila, con estos nombres exactos):

`category, sex, age_min, age_max, belts, modality, class_name, upper_limit`

| Columna | Qué escribir | Ejemplo |
|---|---|---|
| category | Nombre del grupo, igual en todas sus filas | Adulto Femenino |
| sex | `female` o `male` (también femenino/masculino). Vacío = todos | female |
| age_min / age_max | Edades mínima y máxima. Vacío = sin límite | 18 / 29 |
| belts | Cinturones separados por `;`. Vacío = todos | blanca;azul;morada |
| modality | `gi` o `no_gi`. Vacío = ambas | no_gi |
| class_name | Nombre de la categoría de peso | Hasta 52 kg |
| upper_limit | **Peso máximo** de esa categoría, con 2 decimales | 52.00 |

Reglas importantes:

1. **Escriba solo el límite superior.** La categoría "48,01 a 52,00 kg" se escribe con `upper_limit = 52.00`;
   el límite inferior es el máximo de la fila anterior. Quien pesa exactamente 52,00 kg queda en esa categoría;
   quien pesa 52,01 kg pasa a la siguiente.
2. **La última categoría de cada grupo ("más de 60 kg") se deja con `upper_limit` vacío.**
3. Ordene las filas de menor a mayor peso y mantenga juntas las filas de un mismo grupo.
4. Repita en cada fila del grupo los mismos datos de sexo, edad, cinturones y modalidad.

## 2b. ¿El atleta elige su categoría?

En AJP un atleta Máster también puede competir en Adulto, así que varias categorías pueden servirle.
Al cargar las reglas se indica el **modo de selección**:

- **Declarada** (AJP): el atleta se inscribe en una categoría y el sistema solo comprueba que cumpla sus
  requisitos. Se permiten categorías que se cruzan.
- **Automática**: cada atleta cabe en una sola categoría. Si dos categorías se cruzan, el sistema lo señala como error.

## 3. Guardar y cargar

1. En Excel: *Guardar como* → **CSV UTF-8 (delimitado por comas)**. Un CSV con punto y coma y coma decimal
   (`52,50`) también se acepta.
2. En JJWS: botón de importar reglas → elija el archivo → escriba el nombre de la asociación, la versión, la
   **fuente**, la unidad (kg) y cómo cuenta la edad.
3. El sistema **revisa todo** y muestra la lista completa de problemas. Corrija la tabla y vuelva a cargarla.
4. Cuando no haya problemas, revise la vista previa (pruebe con pesos de ejemplo cerca de cada límite) y pulse
   **Aprobar**. Desde ese momento las reglas no se pueden cambiar: si algo cambia, se crea una **versión nueva**.

## 4. Errores frecuentes

| Mensaje | Qué significa | Cómo se corrige |
|---|---|---|
| El límite … no es mayor que el anterior | Filas desordenadas o un peso repetido | Ordenar de menor a mayor |
| La categoría sin límite debe ser la última | Una fila con `upper_limit` vacío está en medio | Moverla al final de su grupo |
| El límite … tiene más decimales de los permitidos | Escribió, por ejemplo, 52.005 | Usar 2 decimales |
| La categoría … se cruza con la categoría … | Un atleta podría caer en dos grupos | Separar edades, sexo, cinturones o modalidad |
| Falta un dato obligatorio de las reglas | Falta la fuente, la versión o la asociación | Completarlo |

## 5. Importante

- Las tablas de este proyecto son **plantillas de ejemplo**, no tablas oficiales. Cargue siempre la tabla de la
  asociación y conserve su fuente.
- Las asociaciones pueden cambiar sus reglas sin aviso: confirme la versión vigente antes de cada torneo.
