# Cómo funciona un crédito en UMA y qué es la ilusión de pago

Fuentes: resumen del proyecto sobre reglas 2026, investigación del proyecto sobre créditos FOVISSSTE indexados a UMA (2007-2026), datos del INEGI y simulación del proyecto con el motor de src/simulador.py; páginas oficiales de FOVISSSTE «Programa Reestructura de UMA a pesos» y «Crédito Mi FOVISSSTE» (gob.mx, consultadas el 1 de diciembre de 2026).

## ¿Qué significa que mi crédito esté en UMA?
Tu deuda se expresa en UMA (una unidad que el INEGI actualiza cada año) y se convierte a pesos con el valor vigente. Cada 1 de febrero la UMA sube y tu saldo en pesos sube en la misma proporción. Tu tasa de interés (de 2 % a 6 %) se cobra sobre ese saldo ya actualizado, por eso se le llama tasa real.

## ¿Cuánto paga el trabajador cada mes?
Se descuenta por nómina el 30 % de su sueldo básico (20 % de la pensión en jubilados). Además, la aportación patronal del 5 % a la Subcuenta de Vivienda ayuda a amortizar capital. Si la mensualidad pactada en UMA supera ese 30 %, la diferencia debe pagarse por cuenta propia; si no se paga, se vuelve adeudo vencido.

## ¿Mi descuento sube si sube mi sueldo?
Sí, y no tienes que hacer nada: tu dependencia te descuenta cada quincena el 30 % de tu sueldo básico de ese momento, así que si tu sueldo sube, tu descuento sube. Lo que pide el crédito (tu obligación de pago) es otra cosa: según FOVISSSTE, se calcula en UMA con el equivalente en UMA de tu sueldo básico al momento de originarse el crédito, y cada febrero sube en pesos con la UMA. Si tu sueldo sube menos que la UMA, el 30 % ya no alcanza y, según FOVISSSTE, debes cubrir la diferencia por los medios autorizados; si no, se acumula como adeudo vencido. Si tu sueldo sube más que la UMA, te descuentan más de lo que pide el crédito; FOVISSSTE dice que los pagos anticipados reducen el saldo sin penalización, pero no se encontró una fuente oficial que diga cómo se aplica ese excedente: confírmalo con FOVISSSTE. La aportación del 5 % de tu dependencia a la Subcuenta de Vivienda también se aplica al crédito mientras trabajas.

## ¿Y si me pensiono?
Al pensionarte, el descuento pasa a ser el 30 % de tu pensión, que suele ser menor que tu último sueldo, y ya no hay aportación de tu dependencia. La obligación sigue subiendo con la UMA, así que es común que el descuento deje de alcanzar y aparezca adeudo.

## ¿Qué datos necesito para calcular cómo va mi crédito?
El año en que empezó; cuánto te prestaron o cuál era tu sueldo básico cuando lo pediste (con uno se estima el otro, suponiendo que te prestaron el máximo; con los dos, el cálculo es más fiel); tu sueldo básico de hoy o, si te pensionaste, tu pensión y el año en que te pensionaste. El plazo, si no lo sabes, suele ser de 30 años. Con tu saldo del estado de cuenta se puede comparar el cálculo con la realidad.

## ¿Qué es la ilusión de pago?
Es cuando vas al corriente pero tu saldo en pesos es mayor que el monto que te prestaron. Pagas cada mes y la deuda no baja, porque cada febrero la UMA la hace crecer. Parece que vas bien, pero no estás avanzando.

## ¿Por qué mi saldo no baja aunque pague?
Porque en los primeros años la mayor parte de tu pago se va a intereses y, además, tu saldo crece con la UMA. Si la UMA sube más de lo que tu pago reduce el capital, el saldo en pesos sube. A esto se le llama amortización negativa.

## ¿Cómo se pasa de ilusión de pago a deterioro?
Si tu sueldo sube menos que la obligación en UMA, el descuento del 30 % deja de alcanzar. Esa diferencia se acumula como adeudo vencido. Con 6 mensualidades vencidas o más el crédito se considera deteriorado, que es el umbral que usan los programas de FOVISSSTE.

## ¿Cuáles son los tres estados de un crédito en este proyecto?
Sano: pagas y tu saldo en pesos baja. Ilusión de pago: pagas, pero tu saldo en pesos es mayor que el monto original. Deteriorado: 6 mensualidades vencidas o más. Esta clasificación es la que usa la página para decirte cómo va tu crédito.

## ¿Cuánto ha subido la UMA?
Entre 2017 y 2026 sus aumentos anuales fueron de 3.35, 6.77, 4.83, 2.83, 3.15, 7.36, 7.82, 4.66, 4.21 y 3.69 por ciento. El promedio compuesto es de 4.85 % al año; el mínimo, 2.83 % (2020), y el máximo, 7.82 % (2023). Para 2026 la UMA vale 117.31 pesos diarios, 3,566.22 mensuales y 42,794.64 anuales.

## ¿Qué escenarios usa la página para proyectar mi crédito en UMA?
Usa tres escenarios que ya ocurrieron: que la UMA suba siempre lo mínimo que ha subido (2.83 %), como en promedio (4.85 %) o lo máximo (7.82 %). No se inventa una inflación; nadie sabe cuánto subirá la UMA en el futuro, así que son tres ejemplos con historia real.
