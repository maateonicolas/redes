# Prompt para Codex - proyecto HTTP/2 vs. HTTP/3

Copia este prompt en Codex con IntelliJ abierto en el proyecto. Trabaja solamente dentro de `redes/proyectos/http2-http3/`.

## Objetivo

Implementa el proyecto académico “Evaluación comparativa del rendimiento de HTTP/2 y HTTP/3 bajo condiciones de red controladas”. El resultado principal será un experimento reproducible que compare los dos protocolos con el mismo servidor y contenido local. El análisis estadístico es obligatorio; un árbol de decisión pequeño es una extensión opcional si se reúne suficiente información experimental.

## Antes de modificar archivos

1. Confirma la raíz Git con `git rev-parse --show-toplevel` y revisa la estructura existente.
2. Lee este directorio, `README.md` y `pyproject.toml`.
3. Conserva intactos `redes/labs/ospf-docker/`, sus evidencias, `redes.iml` y la configuración global de IntelliJ. No renombres ni muevas los laboratorios existentes.
4. No cambies a otra rama ni hagas commit/push. Implementa los cambios en la rama actual y deja que el estudiante los revise.

## Diseño pedido

- Usa Python 3.12, estructura `src/http23lab/`, configuración de dependencias en `pyproject.toml` y documentación en español.
- Crea un servidor local reproducible con Docker Compose. Usa Caddy para servir exactamente el mismo archivo de prueba por HTTP/2 y HTTP/3. Expón TCP y UDP en los puertos necesarios para que HTTP/3 no quede bloqueado. No dependas de sitios públicos para medir.
- Para el cliente, usa una implementación compatible con HTTP/2 y otra con HTTP/3 que se puedan ejecutar desde el entorno del proyecto. Puedes usar HTTPX con soporte HTTP/2 y aioquic para HTTP/3. Si estas dependencias no permiten comprobar con fiabilidad el protocolo negociado, investiga la alternativa mínima y documenta por qué la elegiste.
- No asumas que una opción de comando o el puerto UDP implica que la negociación tuvo éxito. Registra el protocolo realmente negociado y marca como fallida cualquier medición en la que no coincida con el protocolo solicitado.
- La prueba usará el mismo tamaño y contenido para ambos protocolos. Incluye una solicitud de calentamiento separada de las mediciones que se analizan.

## Experimento y datos

Permite ejecutar una matriz pequeña y configurable de condiciones. Mantén fijo el ancho de banda inicial y varía el retardo y la pérdida de paquetes; evita una matriz enorme. Repite cada condición y alterna aleatoriamente el orden de HTTP/2 y HTTP/3 para reducir el efecto de caché y carga.

Implementa, como mínimo, estos campos en cada registro: identificador de ejecución, fecha/hora, protocolo solicitado, protocolo negociado, retardo configurado, pérdida configurada, número de repetición, tiempo hasta el primer byte, duración total, bytes recibidos, caudal calculado, resultado/error y versión/configuración del cliente. Guarda cada medición en CSV bajo `data/raw/`; nunca incluyas resultados inventados.

Aplica retardo y pérdida con herramientas Linux `tc netem` dentro del entorno Docker/WSL2. Comprueba en qué dirección se están afectando los paquetes y descríbelo con precisión. Restablece las reglas al finalizar incluso si ocurre un error. Si Docker Desktop no permite controlar el tráfico como se espera, documenta el límite y propón una opción reproducible; no presentes los valores configurados como valores realmente aplicados sin comprobarlo.

## Análisis y alcance

- Calcula medianas y dispersión por protocolo y condición; muestra los valores individuales relevantes y cuántas mediciones válidas se usaron.
- Genera gráficos comparables para TTFB, duración total y caudal, con títulos, unidades, leyenda y archivo de origen.
- Presenta conclusiones limitadas al laboratorio local. No afirmes que un protocolo siempre es más rápido ni extrapoles a todo Internet.
- Como extensión, agrega un árbol de decisión que prediga qué protocolo tiene menor mediana de duración para una condición de red. Agrupa por condición antes de crear etiquetas y separa entrenamiento/validación por condiciones completas para evitar fuga entre repeticiones. Si el dataset real no es suficiente, explica por qué se omite; no generes datos ficticios para completar el modelo.

## Organización esperada

Crea los archivos necesarios debajo de este directorio. Mantén separados:
- código en `src/http23lab/`;
- Docker y configuración del servidor en `docker/` y `compose.yaml`;
- mediciones crudas y datos derivados en `data/raw/` y `data/processed/`;
- gráficos en `results/figures/`;
- guía de uso y decisiones técnicas en `README.md` y `docs/`.

Añade una interfaz de línea de comandos sencilla para iniciar/detener el servidor, ejecutar una configuración y analizar un CSV. Los parámetros importantes (repeticiones, retardo y pérdida) deben poder cambiarse sin editar el código. Incluye mensajes claros para dependencias ausentes, Docker apagado, puerto ocupado, negociación incorrecta y falta de permisos para `tc`.

## Entrega

Al terminar, resume qué archivos creaste, cómo abrir el módulo Python en IntelliJ y qué comandos debe ejecutar el estudiante para iniciar el servidor, recolectar mediciones y generar el análisis. Separa los pasos que dependen de Docker Desktop/WSL2 de los que se ejecutan en Python. No realices mediciones reales ni inventes resultados.