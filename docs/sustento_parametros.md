# Sustento de los parámetros de la microsimulación

Generado por `notebooks/05_microsimulacion_fovissste.ipynb` a partir de `src/microsim.py`. No editar a mano.

## Regla oficial publicada

| Parámetro | Valor | Fuente | Nota |
|---|---|---|---|
| `descuento_sueldo` | 0.3 | Folleto de créditos FOVISSSTE (gob.mx); Acuerdo 10.02.E.2025 | Descuento por nómina de 30 % del sueldo básico; al pensionarse, 30 % de la pensión |
| `plazo_meses` | 360 | Folleto de créditos FOVISSSTE; art. 185 Ley del ISSSTE | 30 años |
| `plazo_meses_pensionados` | 240 | Reglas del crédito para pensionados (hasta 20 años), según guías públicas | Por confirmar en las Reglas de Otorgamiento |
| `tasa_por_veces_uma` | {2: 0.04, 3: 0.045, 4: 0.0475, 5: 0.05, 6: 0.0525, 7: 0.055, 99: 0.06} | Acuerdo 17.1389.2025 (SIDOF 5763196): rango de 2 a 6 % con descuentos por nivel salarial; folleto: 4 a 6 % | Tasa base 6 % menos el descuento del tramo salarial. Se aplica también a créditos anteriores (supuesto) |

## Medido en una base del proyecto

| Parámetro | Valor | Fuente | Nota |
|---|---|---|---|
| `aportacion_sobre_descuento` | 0.107 | TFOVIS 14U: aportaciones de dependencias / descuento sobre nómina, 2014-2024 | Las aportaciones de 5 % a la subcuenta de vivienda se aplican al crédito |
| `prepago_anual` | 0.0129 | TFOVIS 14U: principal de créditos prepagados / saldo de principal, promedio 2014-2024 | — |
| `aumento_salarial_sector_publico` | {2019: 0.0335, 2020: 0.053, 2021: 0.054, 2022: 0.035, 2023: 0.077, 2024: 0.067, 2025: 0.09, 2026: 0.09} | Acuerdos SHCP-FSTSE (rama administrativa y servicios generales; salario y prestaciones, ponderado): El Financiero, La Razón, La Jornada, La Silla Rota, Urbe Económica, 2019-2026 | Aumento nominal de enero. 2019 solo incluye el 3.35 % ordinario. Maestros y rama médica negocian aparte. Antes de 2019 el sueldo crece con la unidad más el crecimiento real calibrado |
| `tipos_incluidos` | ['credito_tradicional', 'credito_subsidio', 'credito_pensionados', 'credito_conyugales'] | Créditos FOVISSSTE otorgados por tipo y entidad, 2007-2025 (datos.gob.mx) | Se excluyen cofinanciados (Aliados, Respaldados) y créditos en pesos, como hacen los programas |

## Ajustado para reproducir TFOVIS 14U y cifras oficiales

| Parámetro | Valor | Fuente | Nota |
|---|---|---|---|
| `crecimiento_real_sueldo` | 0.02 | Ajustado a la amortización regular y los intereses vencidos de TFOVIS 14U, 2014-2024 (notebook 05) | Crecimiento anual medio del sueldo básico por encima de la unidad del crédito; se usa antes de 2019 y en las proyecciones. Puede estar sobrestimado: el fideicomiso tiene créditos más antiguos que la cohorte simulada |
| `baja_anual` | 0.006 | Ajustado a los intereses vencidos de TFOVIS 14U | Probabilidad anual de dejar el servicio público (se pierde el descuento por nómina) |
| `dispersion_crecimiento_sueldo` | 0.04 | Ajustado a los 76 mil créditos de activos deteriorados que FOVISSSTE identificó en 2026 | Desviación entre personas del crecimiento anual del sueldo |

## Supuesto declarado (se prueba su sensibilidad)

| Parámetro | Valor | Fuente | Nota |
|---|---|---|---|
| `tope_monto_veces_uma_mensual` | 520 | Monto máximo del crédito tradicional reportado como 520 UMA mensuales (fuente secundaria) | Verificar en las Reglas de Otorgamiento |
| `choque_anual_sueldo` | 0.03 | — | Variación aleatoria anual del sueldo (log) |
| `piso_salario_minimo` | True | Art. 123 constitucional: ningún salario puede ser inferior al mínimo | El sueldo básico no baja del salario mínimo; da un canal real a la brecha SM-UMA |
| `edad_retiro` | (60, 3, 55, 68) | — | Normal(media, desviación) recortada a [mín, máx] |
| `reemplazo_pension` | (0.6, 1.0) | — | Pensión / sueldo básico al retiro, uniforme |
| `pago_directo_tras_baja` | 0.25 | — | Proporción que sigue pagando por su cuenta al dejar el servicio |
| `dependencia_morosa_anual` | 0.02 | Los programas excluyen a 'dependencias morosas': el fenómeno existe | Probabilidad anual de que la dependencia deje de enterar descuentos de 3 a 9 meses |
| `mujeres` | 0.5 | Provisional hasta descargar el SNIIV | — |
| `edad_origen` | {'29 o menos': (0.2, 22, 29), '30 a 59': (0.78, 30, 59), '60 o más': (0.02, 60, 70)} | Provisional hasta descargar el SNIIV (grupos del cubo FOVISSSTE) | Proporción, edad mínima y máxima |
| `rango_salarial` | {'2.6 o menos': (0.15, 1.5, 2.6), '2.61 a 4.00': (0.35, 2.61, 4.0), '4.01 a 6.00': (0.3, 4.01, 6.0), '6.01 a 9.00': (0.13, 6.01, 9.0), '9.01 a 12.00': (0.04, 9.01, 12.0), 'Más de 12': (0.03, 12.01, 16.0)} | Provisional hasta descargar el SNIIV (rangos del cubo FOVISSSTE, en veces la unidad mensual) | Proporción, mínimo y máximo de veces la unidad |
| `n_creditos` | 60000 | — | Tamaño de la muestra simulada; cada crédito representa a varios |
| `semilla` | 801 | — | — |
