# Protocolo de validación experimental (OE3)

Objetivo: medir el **margen de error** de MetriK en **área**, **perímetro** y **cada esquina**, comparando por
cada caso tres fuentes:

| Fuente | De dónde sale | Para qué |
|---|---|---|
| **App sin suavizar** (crudo) | Capa `CRUDO` del DXF «comparar»: el trazo tal como lo captó el celular | Error de los sensores |
| **App suavizada** | Capa `MUROS` del mismo DXF: el plano que entrega MetriK | Margen de error de la app |
| **Wincha** | Lados y diagonales medidos a mano, 3 lecturas cada uno | La referencia («la verdad») |

Si se exportara solo el plano suavizado, compararlo con la app daría 0 de error: por eso el trazo crudo se
exporta aparte (`GET /surveys/{id}/export/dxf?etapa=crudo|comparar`, botones «DXF sin suavizar» y «DXF comparar»).

## 1. Materiales

- Celular con la APK que tenga los botones «DXF sin suavizar» y «DXF comparar», apuntando a un backend que
  tenga la rama `feature/dxf-trazo-crudo` desplegada. Si el servidor no la tiene, ignora `etapa` y devuelve el
  plano suavizado: revisar que el DXF traiga la capa `CRUDO`.
- Wincha de 5 m o más (en exteriores, de 30 m o 50 m), tiza o cinta de papel para marcar las esquinas.
- Planilla `wincha.csv` por caso (se crea con `--plantilla`, ver § 5).
- AutoCAD o LibreCAD para medir el DXF.

## 2. Casos (mínimo 10)

| Caso | Tipo | Forma | Esquinas | Diagonales mínimas |
|---|---|---|---|---|
| C01 | Interior | Rectángulo (aula o sala) | 4 | 1 (mejor 2) |
| C02 | Interior | Rectángulo grande | 4 | 2 |
| C03 | Interior | Ambiente en L (cóncavo) | 6 | 3 |
| C04 | Interior | Cocina o pasillo angosto | 4 | 2 |
| C05 | Interior | Ambiente en T o U (cóncavo) | 8 | 5 |
| C06 | Exterior | Trapecio (patio, losa) | 4 | 2 |
| C07 | Exterior | Pentágono irregular (convexo) | 5 | 2 |
| C08 | Exterior | Estrella de 5 puntas con tiza o cuerda (cóncava) | 10 | 7 + 2 de control |
| C09 | Exterior | Hexágono cóncavo | 6 | 3 |
| C10 | Exterior | Terreno o parque real | 4–6 | n − 3 |

Con **n esquinas** se necesitan los **n lados** y **al menos n − 3 diagonales**. Las mínimas son un abanico
desde la esquina A (A-C, A-D, …). En figuras **cóncavas** (L, T, U, estrella) medir además 1 o 2 diagonales
entre puntas no vecinas (por ejemplo B-F): sin ellas la figura puede «doblarse» y el script lo avisa.

## 3. En el campo, por cada caso

1. Marcar las esquinas con tiza y letras **A, B, C…** en el orden del borde.
2. **Wincha:** medir cada lado y cada diagonal **3 veces** (soltando y volviendo a tensar), en metros con
   3 decimales. Anotar en `wincha.csv`.
3. **App, 3 corridas:** recorrer el borde 3 veces (cada corrida es una medición nueva). No hace falta empezar
   siempre en A: el script encuentra la esquina de partida y el sentido.
4. En cada corrida: sincronizar y tocar **«DXF comparar»**. Renombrar los archivos a `corrida1.dxf`,
   `corrida2.dxf`, `corrida3.dxf` y copiarlos a la carpeta del caso.
5. Foto del lugar con las letras de las esquinas (anexo del informe).

## 4. En AutoCAD o LibreCAD (control)

Abrir `corrida1.dxf`. La capa `MUROS` (blanca, con cotas) es el plano suavizado y la capa `CRUDO` (magenta) el
trazo sin suavizar. Medir el área y el perímetro de cada polilínea:

- **AutoCAD:** comando `AREA` → opción `Objeto` → seleccionar la polilínea (da área y perímetro), o `LIST`.
- **LibreCAD:** menú *Herramientas → Medir → Área poligonal*, marcando los vértices.

Anotarlos en `caso.json` → `"cad"`. El script los compara con su propio cálculo (columnas `cad_*_dif_*`): la
diferencia debe ser de milímetros. Hacer captura de pantalla de cada medición (anexo).

## 5. Procesar

```bash
cd backend
# carpeta de un caso nuevo con caso.json y wincha.csv para llenar
python scripts/validacion_experimental.py --plantilla ../validacion/casos/C01_sala
# todos los casos → tablas (con la misma semilla, siempre los mismos resultados)
python scripts/validacion_experimental.py --casos ../validacion/casos --salida ../validacion/resultados/2026-12-10
```

En esta máquina, correrlo dentro de Docker como las pruebas (Windows bloquea una DLL de pandas).

| Archivo | Contenido | Uso en el informe |
|---|---|---|
| `corridas.csv` | Una fila por corrida: área y perímetro de wincha, crudo y suavizado; errores en m² / m y %; efecto del suavizado; control CAD | Tablas de OE1–OE3 (5.4) |
| `esquinas.csv` | Error de cada esquina, crudo y suavizado | Error por hito (5.4) |
| `resumen.csv` / `resumen.md` | n, media, DE, MAE, RMSE, máximo e IC 95 % por métrica, para todos, interior y exterior | 5.4 y 5.6 |
| `entorno.txt` | Fecha, commit, versión de Python y semilla | Anexo 9 (reproducibilidad) |

## 6. Método de cálculo (para la sección 5.3)

- **Esquinas según la wincha:** ajuste por mínimos cuadrados (Gauss-Newton) de las coordenadas que mejor cumplen
  las distancias medidas, con A en el origen y B sobre el eje x. El residuo RMS (`wincha_residuo_rms_m`) mide la
  coherencia de las lecturas: si pasa de ~2 cm, revisar la planilla.
- **Correspondencia:** de las esquinas del plano suavizado se elige la de partida y el sentido cuyas distancias
  más se parecen a las de la wincha.
- **Error por esquina:** el plano suavizado se lleva al marco de la wincha con la transformación rígida de mínimos
  cuadrados (rotación + traslación, sin escala; Kabsch). eᵢ = |R·aᵢ + t − pᵢ|. El trazo crudo se mueve con la
  misma transformación y su error es la distancia de cada esquina real al trazo.
- **Área y perímetro:** wincha = área de las esquinas ajustadas (fórmula de Gauss) y suma de los lados medidos.
  Error = valor − wincha (m², m y %).
- **Efecto del suavizado:** |E%(suavizado)| − |E%(crudo)|, en puntos porcentuales; negativo = el suavizado mejora.
- **Resumen:** media, DE muestral, MAE, RMSE, máximo e IC 95 % de la media por bootstrap percentil
  (10 000 remuestreos, semilla fija 20261208).
