# Metodología: definiciones matemáticas y validación objetiva

Este documento fija **cómo se calcula cada cosa** en FFStats y **cómo se comprueba con los propios datos** que funciona.

Principio: ninguna decisión depende de la opinión de nadie. El criterio de expertos (amigos futboleros) solo se usa al final como contraste opcional, y **nunca entra en el modelo**.

Notación: jugador $i$, temporada $s$, grupo de posición $g$, equipo $t$, minutos $m_{is}$, métrica $k$.

---

## 1. Normalización por 90 minutos

$$x^{90}_{isk} = \frac{90 \cdot X_{isk}}{m_{is}}$$

donde $X_{isk}$ es el total de la métrica $k$ (goles, xG, pases clave…) en la temporada.

## 2. Contracción bayesiana empírica (pocos minutos)

Un jugador con 200 minutos y 2 goles tiene 0,9 goles/90 por pura suerte. En lugar de un corte arbitrario de minutos, cada tasa se **acerca a la media de su grupo** en proporción inversa a los minutos jugados:

$$\tilde{x}_{ik} = \frac{m_i \, x^{90}_{ik} + \kappa_k \, \mu_{gk}}{m_i + \kappa_k}$$

- $\mu_{gk}$: media del grupo de posición, ponderada por minutos.
- $\kappa_k$: "minutos de credibilidad" de la métrica. **Se estima de los datos** por el método de los momentos: $\kappa_k = \sigma^2_{\text{ruido},k} / \sigma^2_{\text{real},k}$. La varianza observada entre jugadores se separa en ruido de muestreo (que baja con los minutos) y diferencias reales de habilidad.

Las métricas que hacen las cosas más estables (tiros, toques) tendrán $\kappa$ pequeño. Las ruidosas (goles, asistencias) lo tendrán grande.

Para **proporciones** (precisión de pase, regates completados) se usa el modelo beta-binomial:

$$\tilde{p}_i = \frac{a_i + \alpha}{n_i + \alpha + \beta}$$

con $\alpha, \beta$ ajustados por momentos a la distribución del grupo.

Umbrales: los jugadores con $m_i \geq 450$ se muestran en la web y los que tienen $m_i \geq 900$ entrenan los modelos. Son umbrales de visualización, no de corrección: la corrección la hace la contracción.

## 3. Grupos de posición

$g \in \{\text{POR}, \text{DFC}, \text{LAT}, \text{MC}, \text{EXT}, \text{DC}\}$.

La posición viene de la posición declarada (Transfermarkt para el detalle y Understat como respaldo). Un jugador que juega en varias puestos se asigna a la posición con más minutos, usando la posición partido a partido de `appearances` de Understat. Como validación posterior, la propia posición se puede predecir a partir de las métricas: los errores de clasificación señalan jugadores híbridos.

## 4. Percentiles

Dentro de cada grupo $g$ y temporada $s$, entre los jugadores con $m \geq 450$:

$$P_{ik} = 100 \cdot \frac{\#\{j : \tilde{x}_{jk} < \tilde{x}_{ik}\} + \tfrac{1}{2}\#\{j \neq i : \tilde{x}_{jk} = \tilde{x}_{ik}\}}{N_g}$$

Las métricas donde "menos es mejor" (faltas cometidas, balones perdidos) se invierten. Hay dos modos: percentil dentro de su liga y dentro de las 5 grandes juntas.

## 5. Vector de estilo

Las métricas por 90 están muy sesgadas (muchos ceros y una cola larga), así que en vez de z-scores clásicos se usa **gaussianización por rangos**:

$$z_{ik} = \Phi^{-1}\!\left(\frac{P_{ik}}{100}\right)$$

donde $\Phi^{-1}$ es la inversa de la normal estándar. Es robusta a valores extremos y deja todas las métricas en la misma escala.

## 6. Roles (clustering, no supervisado)

Para cada grupo de posición $g$:

1. **Reducción de dimensión con PCA** sobre la matriz $Z_g$. El número de componentes $q$ se elige con el **análisis paralelo de Horn**: se conservan los componentes cuyo autovalor supera el percentil 95 de los autovalores obtenidos con datos permutados al azar. No hay que elegir "un 85 %" a ojo.
2. **Mezcla de gaussianas (GMM)** sobre los $q$ componentes:
   $$p(\mathbf{y}) = \sum_{c=1}^{K} \pi_c \, \mathcal{N}(\mathbf{y} \mid \boldsymbol{\mu}_c, \boldsymbol{\Sigma}_c)$$
   ajustada con EM. $K \in \{2, \dots, 8\}$ se elige minimizando el $\text{BIC} = -2 \log \hat{L} + p \log n$. Cada jugador recibe una **pertenencia parcial** $r_{ic} = P(c \mid \mathbf{y}_i)$, por ejemplo 70 % rol A y 30 % rol B.
3. **Nombre del rol, automático:** se proyecta el centroide $\boldsymbol{\mu}_c$ de vuelta a las métricas originales y se toman las 3 con mayor $|z|$. Por ejemplo, alto xGBuildup, alto pases clave y bajo tiros da "organizador". El nombre sale de un vocabulario fijo según esas métricas, no de una votación.

**Validación objetiva de los roles:**

| Prueba | Qué mide | Criterio |
|---|---|---|
| **Estabilidad bootstrap** (Hennig, 2007) | ¿Sale el mismo cluster al remuestrear los jugadores? | Jaccard medio por cluster ≥ 0,75 ("estable"). Si es < 0,5, el cluster se descarta |
| **Estabilidad temporal** | Un jugador que sigue en el mismo equipo debería mantener su rol entre $s$ y $s+1$ | Proporción que lo mantiene, significativamente mayor que la línea base obtenida permutando las etiquetas ($p < 0{,}01$) |
| **Separación** | ¿Los clusters están bien diferenciados? | Silueta media > 0, comparada entre valores de $K$ |

La estabilidad temporal **necesita al menos dos temporadas con las mismas métricas**. Por eso el histórico es imprescindible para validar, aunque no lo sea para calcular (sección 10).

## 7. Similitud entre jugadores

**Distancia** en el espacio PCA *blanqueado*, es decir, con cada componente dividido por su desviación típica. Equivale a la distancia de Mahalanobis sobre $Z$ y evita que métricas muy correlacionadas (goles y xG) cuenten dos veces:

$$d(i, j) = \left\lVert \Lambda^{-1/2} V^\top (\mathbf{z}_i - \mathbf{z}_j) \right\rVert_2$$

La web muestra un índice de 0 a 100 basado en el rango de $d$ entre todos los candidatos del grupo, y las 3 métricas que más acercan y más separan a los dos jugadores (contribución $(z_{ik} - z_{jk})^2$ de cada una).

**Validación objetiva: test de autorrecuperación.** Para cada jugador con $m \geq 900$ en dos temporadas seguidas:
- se busca su vector de la temporada $s$ entre **todos** los vectores de la temporada $s+1$;
- se anota la posición en la que aparece él mismo.

Métricas: acierto top-1 y top-5 y rango mediano, frente a la línea base aleatoria ($1/N$). Si el sistema reconoce al mismo jugador un año después, es que mide el estilo y no ruido.

Esta prueba también sirve para **elegir objetivamente** el conjunto de métricas, los pesos y la distancia: se queda la configuración con mejor autorrecuperación.

## 8. Valoración global (nota del jugador)

Los pesos de cada métrica **salen de su relación con el rendimiento del equipo**, siguiendo la idea del *Box Plus-Minus* del baloncesto:

1. Para cada equipo y temporada, la variable a explicar es la diferencia de xG por partido: $y_t = (\text{xG} - \text{xGA})/\text{PJ}$. Se usa xG y no goles porque es mucho menos ruidosa.
2. Las variables explicativas son las métricas por 90 del equipo, como media de sus jugadores ponderada por minutos: $\bar{x}_{tk} = \sum_{i \in t} m_i \, \tilde{x}_{ik} / \sum_{i \in t} m_i$.
3. **Regresión ridge**: $\hat{\boldsymbol\beta} = \arg\min_{\boldsymbol\beta} \lVert \mathbf{y} - \bar{X}\boldsymbol\beta \rVert^2 + \lambda \lVert \boldsymbol\beta \rVert^2$, con $\lambda$ elegido por validación cruzada **por temporadas** para no filtrar información del futuro. Hay unas 880 temporadas de equipo (5 ligas × ~20 equipos × 9 temporadas).
4. Nota del jugador, relativa a su grupo: $R_i = \sum_k \hat\beta_k (\tilde{x}_{ik} - \mu_{gk})$.

**Validación:** $R^2$ fuera de muestra en temporadas reservadas y correlación de $R_i$ entre temporadas consecutivas (fiabilidad test-retest).

## 9. Modelo de xG propio

Con los tiros de Understat (405.000 tiros, coordenadas $x, y \in [0,1]$ con la portería atacada en $x = 1$), pasando a metros en un campo de 105 × 68:

$$X = (1 - x) \cdot 105, \qquad Y = (y - 0{,}5) \cdot 68$$
$$d = \sqrt{X^2 + Y^2}, \qquad \theta = \arctan\!\left(\frac{7{,}32 \, X}{X^2 + Y^2 - (7{,}32/2)^2}\right)$$

$\theta$ es el ángulo con el que se ve la portería, y se corrige al rango $[0, \pi]$.

- **Modelo base**: regresión logística, $\operatorname{logit} P(\text{gol}) = \beta_0 + \beta_1 d + \beta_2 \theta + \beta_3 \cdot \text{cabeza} + \text{situación} + \text{acción previa}$.
- **Modelo avanzado**: gradient boosting (`HistGradientBoostingClassifier`).
- **Partición temporal**: entrenamiento 2017/18 a 2023/24, validación 2024/25 y test 2025/26. Nunca partición aleatoria, para no mezclar partidos de la misma temporada.
- **Métricas**: log-loss, Brier score, AUC y calibración (diagrama de fiabilidad y ECE). Se compara con el xG oficial de Understat sobre los mismos tiros.

## 10. Uso del histórico

**¿Hace falta información de temporadas pasadas?**

- **Para calcular** roles, similitud y percentiles de una temporada: no, basta con esa temporada y la contracción de la sección 2.
- **Para que las estimaciones sean estables**: ayuda. Se puede combinar con temporadas anteriores ponderando más las recientes:
  $$\bar{x}_{ik} = \frac{\sum_s w_s \, m_{is} \, \tilde{x}_{isk}}{\sum_s w_s \, m_{is}}, \qquad w_s = 2^{-(S - s)/h}$$
  La vida media $h$ (en temporadas) **se elige objetivamente**: la que mejor predice las métricas por 90 de la temporada siguiente (mínimo error cuadrático en validación).
- **Para validar**: sí, es imprescindible. La estabilidad temporal (sección 6), la autorrecuperación (sección 7), la fiabilidad de la nota (sección 8) y el modelo de xG (sección 9) necesitan varias temporadas.

| Bloque de métricas | Histórico disponible |
|---|---|
| Ofensivas y creativas (xG, xA, xGChain, xGBuildup, pases clave, tiros) | ✅ 2017/18 a 2025/26 (Understat vía xGTables) |
| Defensivas y de pase (entradas, intercepciones, duelos, pases, regates) | Gratis: 2022/23 a 2024/25 (API-Football). 2025/26 y 2026/27 solo de pago |
| Valor de mercado, edad, posición | ✅ hasta junio de 2026 (Transfermarkt) |

## 11. Comparación entre ligas

Los percentiles por liga no dicen si un 90 % en la Eredivisie equivale a un 90 % en la Premier. Para ajustarlo se estima la **fuerza relativa de las ligas con los jugadores que cambian de liga**: para cada métrica, la diferencia media de sus valores por 90 antes y después del traspaso, controlando por la edad. Es objetivo y se calcula con los propios datos. Queda para la fase 6, junto con las ligas de nivel 2.

## 12. Qué queda para el criterio humano (opcional)

Una sola cosa: un **contraste a ciegas al final**. Se enseñan a alguien que entienda de fútbol los 5 jugadores más representativos de cada rol, o los similares sugeridos mezclados con otros al azar, y se le pide que detecte los buenos. Sirve para detectar errores groseros, pero **no modifica ningún parámetro**.
