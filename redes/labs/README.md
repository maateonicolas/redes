# Laboratorios de Redes de Computadores

## OSPF con Docker

El [laboratorio OSPF](ospf-docker/) usa dos routers FRRouting y dos hosts en tres redes Docker. La práctica consiste en configurar OSPF, verificar las adyacencias y las rutas, y observar la convergencia al cambiar los costos o interrumpir un enlace.

Inicia Docker Desktop y abre una terminal en `redes/labs/ospf-docker/`. La primera compilación requiere acceso a Internet para descargar las imágenes y los paquetes.

```shell
docker compose config --quiet
docker compose up -d --build
```

La configuración OSPF se realiza durante la práctica. Para detener los contenedores conservando los volúmenes, ejecuta `docker compose down`. Guarda tus evidencias antes de eliminar volúmenes o recrear contenedores.

- [Instrucciones del laboratorio](ospf-docker/LEEME.txt)
- [Informe OSPF](ospf-docker/evidencias/Informe_OSPF_Docker.docx)
- [Captura de tráfico OSPF](ospf-docker/evidencias/ospf.pcap)
- [Configuraciones y registros de los experimentos](ospf-docker/evidencias/)
