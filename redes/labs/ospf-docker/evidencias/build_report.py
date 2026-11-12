from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pathlib import Path

out = Path(r'C:\Users\Maateonicolas\Documents\USFQ_Semestre\redes\redes\labs\ospf-docker\evidencias\Informe_OSPF_Docker.docx')
doc = Document()
sec = doc.sections[0]
sec.top_margin = Inches(.72); sec.bottom_margin = Inches(.7); sec.left_margin = Inches(.78); sec.right_margin = Inches(.78)
styles = doc.styles
normal = styles['Normal']; normal.font.name='Aptos'; normal.font.size=Pt(10.3); normal.font.color.rgb=RGBColor(35,43,52)
normal.paragraph_format.space_after=Pt(5); normal.paragraph_format.line_spacing=1.08
for nm,size in [('Title',27),('Subtitle',13),('Heading 1',18),('Heading 2',13)]:
    st=styles[nm]; st.font.name='Aptos Display' if nm!='Subtitle' else 'Aptos'; st.font.size=Pt(size); st.font.color.rgb=RGBColor(0,0,0)
    if nm.startswith('Heading'): st.paragraph_format.space_before=Pt(12); st.paragraph_format.space_after=Pt(4); st.paragraph_format.keep_with_next=True
styles['Title'].font.bold=True; styles['Subtitle'].font.color.rgb=RGBColor(82,96,110)

# helpers
def shade(cell, fill):
    tcPr=cell._tc.get_or_add_tcPr(); shd=OxmlElement('w:shd'); shd.set(qn('w:fill'),fill); tcPr.append(shd)
def set_cell_text(cell,text,bold=False,color=None,size=9.2):
    cell.text=''; p=cell.paragraphs[0]; p.paragraph_format.space_after=Pt(2); r=p.add_run(text); r.bold=bold; r.font.name='Aptos'; r.font.size=Pt(size)
    if color: r.font.color.rgb=RGBColor(*color)
    cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER

def para(text='',boldlead=None,style=None):
    p=doc.add_paragraph(style=style) if style else doc.add_paragraph()
    if boldlead and text.startswith(boldlead):
        p.add_run(boldlead).bold=True; p.add_run(text[len(boldlead):])
    else: p.add_run(text)
    return p

def bullet(text):
    p=doc.add_paragraph(style='List Bullet'); p.paragraph_format.space_after=Pt(2); p.add_run(text); return p

def q(n,title,answer,visual=None):
    doc.add_heading(f'Pregunta {n}', level=2)
    p=doc.add_paragraph(); r=p.add_run(title); r.italic=True; r.font.color.rgb=RGBColor(82,96,110); p.paragraph_format.space_after=Pt(4)
    doc.add_paragraph(answer)
    if visual:
        p=doc.add_paragraph(); p.paragraph_format.space_after=Pt(7); r=p.add_run('Captura sugerida: '); r.bold=True; p.add_run(visual)

# header/footer
header=sec.header.paragraphs[0]; header.alignment=WD_ALIGN_PARAGRAPH.RIGHT
r=header.add_run('REDES DE COMPUTADORES  |  LABORATORIO OSPF'); r.font.name='Aptos'; r.font.size=Pt(8); r.font.color.rgb=RGBColor(100,110,120)
footer=sec.footer.paragraphs[0]; footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=footer.add_run('Laboratorio OSPF con Docker  •  '); r.font.size=Pt(8); r.font.color.rgb=RGBColor(100,110,120)
fld=OxmlElement('w:fldSimple'); fld.set(qn('w:instr'),'PAGE'); footer._p.append(fld)

p=doc.add_paragraph(style='Title'); p.add_run('Laboratorio OSPF con Docker')
p=doc.add_paragraph(style='Subtitle'); p.add_run('Informe de configuración y resultados')
p=doc.add_paragraph(); p.paragraph_format.space_before=Pt(12); p.add_run('Estudiante: ').bold=True; p.add_run('____________________________________')
p=doc.add_paragraph(); p.add_run('Fecha de ejecución: ').bold=True; p.add_run('12 de noviembre de 2026')

doc.add_heading('Resumen', level=1)
para('Se configuraron dos routers FRRouting en el área 0 y se comprobó el intercambio OSPF que conecta las LAN 10.1.1.0/24 y 10.1.3.0/24. Tras converger, r2 fue DR y r1 BDR; ambos routers instalaron la ruta remota con distancia administrativa 110 y métrica OSPF 20. Los pings entre hosts funcionaron en ambos sentidos. Los experimentos de apagar OSPF, cambiar costos, anunciar una loopback, interrumpir el enlace y modificar temporizadores mostraron los efectos previstos; al final se restauró la configuración base.')
para('La carpeta de evidencias incluye registros de terminal, configuraciones guardadas y un PCAP real. El informe editable está completo en texto. Para generar el PDF de entrega faltan las capturas de pantalla auténticas enumeradas al final; los registros de texto y el PCAP no se presentan como capturas de pantalla.')

doc.add_heading('Topología y direccionamiento', level=1)
t=doc.add_table(rows=1, cols=4); t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.style='Table Grid'
for c,txt in zip(t.rows[0].cells,['Subred','Interfaz/router','Dirección','Uso']): set_cell_text(c,txt,True,(255,255,255)); shade(c,'233B53')
rows=[('10.1.1.0/24','r1 eth0','10.1.1.1','LAN de host1; puerta de enlace 10.1.1.1'),('10.1.1.0/24','host1 eth0','10.1.1.10','Host de origen'),('10.1.2.0/24','r1 eth1','10.1.2.1','Enlace de tránsito'),('10.1.2.0/24','r2 eth1','10.1.2.2','Enlace de tránsito'),('10.1.3.0/24','r2 eth0','10.1.3.1','LAN de host2; puerta de enlace 10.1.3.1'),('10.1.3.0/24','host2 eth0','10.1.3.10','Host de destino')]
for row in rows:
    cells=t.add_row().cells
    for c,txt in zip(cells,row): set_cell_text(c,txt,size=8.8)
para('Compose define .254 como gateway de las redes bridge de Docker, pero los contenedores host no lo usan: host/start.sh instala una ruta por defecto vía la variable ROUTER, que Compose fija en la dirección .1 de cada router. No se agregaron direcciones duplicadas; Compose ya configura las direcciones de eth0 y eth1.')

doc.add_heading('Respuestas', level=1)
q(1,'Explique Docker Desktop, Docker Compose, zebra y ospfd. ¿Dónde se ejecuta Linux en Docker Desktop para macOS?','Docker Desktop integra el motor Docker y sus herramientas para crear, ejecutar y observar contenedores, redes y volúmenes. Docker Compose declara la topología en compose.yaml y coordina varios servicios con una configuración común. Zebra (en FRR, el demonio de plano de rutas) intercambia rutas con el kernel y los otros demonios; ospfd implementa OSPFv2, forma vecinos, intercambia LSAs y calcula rutas. En macOS, los contenedores Linux se ejecutan dentro de la máquina virtual Linux administrada por Docker Desktop. En esta ejecución, el cliente Windows se conectó al motor Linux de Docker Desktop.')
q(2,'Identifique subredes, interfaces y gateways. ¿Por qué .254 no es el gateway de los hosts?','La topología tiene las subredes 10.1.1.0/24 (r1 eth0 10.1.1.1 y host1 10.1.1.10), 10.1.2.0/24 (r1 eth1 10.1.2.1 y r2 eth1 10.1.2.2) y 10.1.3.0/24 (r2 eth0 10.1.3.1 y host2 10.1.3.10). Las puertas de enlace de host1 y host2 son 10.1.1.1 y 10.1.3.1. Compose reserva .254 como gateway de cada red Docker, pero el script del host crea la ruta por defecto vía ROUTER, valor que apunta al router .1.')
q(3,'Compare el ping al router local y al host remoto antes de OSPF. Explique con las tablas de rutas.','El resultado previo comunicado para host1 hacia 10.1.3.10 fue “From 10.1.1.1 Destination Net Unreachable”, 100 % de pérdida. La inspección capturada antes de configurar OSPF mostró en r1 únicamente rutas conectadas 10.1.1.0/24 y 10.1.2.0/24, y en host1 una ruta por defecto vía 10.1.1.1; r1 aún no tenía ruta a 10.1.3.0/24. Por eso generó el error. No se conservó una salida ni captura del ping local previo; una ruta conectada permite esperar que host1 alcance 10.1.1.1, pero ese resultado no se atribuye como medición observada.')
q(4,'¿Qué seleccionan las sentencias network, para qué sirve router ID y por qué eth0 es pasiva? ¿Se anuncia la LAN?','Las sentencias network hacen que OSPF incluya las interfaces cuyas direcciones coinciden con esos prefijos en el área indicada; no asignan direcciones IP. El router ID identifica de forma estable al router en los mensajes OSPF y LSAs. eth0 es pasiva para anunciar su LAN sin enviar Hellos ni intentar formar vecinos con los hosts. La LAN sí se anuncia como red stub dentro del Router-LSA. Las direcciones IP de eth0/eth1 provinieron de Compose.')
q(5,'Registre vecino y estado FULL. Distinga router ID, dirección del enlace y rol DR/BDR. ¿Por qué 2-Way no basta?','En la observación base, r1 tuvo vecino ID 2.2.2.2 en 10.1.2.2, estado Full/DR; por tanto, ese vecino era DR y r1 era BDR. En r2, el vecino ID 1.1.1.1 estaba en 10.1.2.1, estado Full/Backup; r2 era DR y r1 BDR. El router ID es una identidad lógica; 10.1.2.1/.2 son direcciones de interfaz del enlace. 2-Way confirma que se reciben Hellos bidireccionales, pero no que haya terminado el intercambio y sincronización de bases de datos que caracteriza FULL.')
q(6,'Identifique las rutas OSPF remotas, siguiente salto, interfaz y métrica. Distinga rutas conectadas, aprendidas y tabla Linux.','En r1, O>* 10.1.3.0/24 [110/20] vía 10.1.2.2 por eth1. En r2, O>* 10.1.1.0/24 [110/20] vía 10.1.2.1 por eth1. El primer número, 110, es la distancia administrativa de OSPF en FRR; el segundo, 20, es la métrica OSPF calculada como suma de costos de salida. Con costo automático, el tránsito aporta 10 y la interfaz stub de la LAN remota aporta 10. En la tabla Linux aparecen las redes de interfaz como conectadas (proto kernel) y las redes remotas como proto ospf, metric 20. La tabla FRR identifica origen, selección, distancia y costo; Linux instala la ruta de reenvío.')
q(7,'Identifique Router-LSA y Network-LSA. ¿Qué representa cada una y cómo se relaciona Network-LSA con DR?','La base del área 0 mostró Router-LSA con IDs/anunciadores 1.1.1.1 y 2.2.2.2, uno por router: describen enlaces de cada router, incluidas LAN stub y el tránsito. También mostró un Network-LSA con Link State ID 10.1.2.2 y Advertising Router 2.2.2.2. El DR del segmento Ethernet genera el Network-LSA y enumera los routers conectados al segmento; en el estado base el DR era r2 (10.1.2.2). La elección cambió durante el experimento de apagar/reactivar eth1, como reflejan los registros.')
q(8,'Presente pings en ambos sentidos y traceroute desde host1. Explique saltos y por qué ping al vecino no prueba extremo a extremo.','En la medición base se obtuvieron 4/4 respuestas, 0 % de pérdida, de host1 a 10.1.3.10 y de host2 a 10.1.1.10. El traceroute desde host1 mostró 10.1.1.1, 10.1.2.2 y 10.1.3.10: gateway r1, dirección de tránsito r2 y host destino. Un ping a la dirección de r2 solo comprueba alcance al vecino; no comprueba que existan rutas de retorno, reenvío por ambas LAN ni conectividad con el host final.')
q(9,'¿Qué ruta desaparece al desactivar OSPF en r1 y qué ocurre al ping? Muestre la recuperación.','Antes del corte r1 tenía 10.1.3.0/24 vía 10.1.2.2 y host1 respondía 3/3. Tras `router ospf` / `shutdown`, desapareció esa ruta de FRR y de `ip route` de Linux; el ping a host2 recibió tres mensajes “Destination Net Unreachable” desde 10.1.1.1 (100 % de pérdida). Al reactivar OSPF, reapareció FULL y la ruta [110/20]; los pings desde ambos hosts respondieron 3/3. Como el enlace estaba arriba, la pérdida de la ruta al detener el proceso muestra que el reenvío dependía del anuncio OSPF.')
q(10,'Compruebe configuración y ping después de recrear contenedores. Diferencie write memory, compose down y down -v.','Se guardó la configuración con `write memory` y se recrearon los contenedores con `docker compose up -d --force-recreate`. Los volúmenes nombrados r1-config y r2-config conservaron `/etc/frr/frr.conf`; después de converger, ambos vecinos volvieron a FULL, las rutas remotas quedaron en [110/20] y host1 obtuvo 3/3 respuestas. `write memory` persiste la configuración FRR en el volumen montado. `docker compose down` elimina contenedores y redes del proyecto, pero conserva volúmenes. `docker compose down -v` elimina además los volúmenes nombrados y borra esas configuraciones. No se ejecutó `down -v`.')
q(11,'Identifique Hello, DBD, LSR, LSU y LSAck, direcciones, router ID e intervalos; explique frecuencias.','El PCAP real de eth1 filtrado por protocolo IP 89 se exportó como `ospf.pcap` (7,122 bytes). La decodificación detallada registró 67 mensajes: 39 Hello, 5 Database Description (DBD), 2 Link State Request (LSR), 13 Link State Update (LSU) y 8 Link State Acknowledgment (LSAck). Los Hellos salieron de 10.1.2.1 (router ID 1.1.1.1) y 10.1.2.2 (router ID 2.2.2.2) hacia 224.0.0.5; mostraron Hello 10 s y Dead 40 s. DBD resume la base de datos durante sincronización; LSR pide LSAs que faltan; LSU entrega LSAs nuevos/actualizados; LSAck confirma su recepción. Los Hellos son periódicos. DBD/LSR se concentran en formación o resync; LSU/LSAck ocurren ante cambios y confirmaciones, por lo que no tienen la misma periodicidad. El PCAP contiene actualizaciones tras el cambio de costo, anuncio de loopback y recuperación del enlace.')
q(12,'Compare métrica antes/después de fijar costo 100 en eth1 de r1. ¿Cambia también r2?','Antes, r1 aprendía 10.1.3.0/24 con [110/20]. Con `ip ospf cost 100` en eth1 de r1, su ruta pasó a [110/110]. El 110 inicial siguió siendo la distancia administrativa; el segundo 110 era la métrica OSPF. r2 mantuvo [110/20] hacia 10.1.1.0/24 porque el cambio afectó el costo de salida de r1, no el de r2. El ping host1-host2 siguió con 3/3 respuestas. `no ip ospf cost` restauró el costo automático y ambas rutas volvieron a métrica 20.')
q(13,'Después de añadir 1.1.1.1/32 a lo de r1, identifique el anuncio y ruta aprendida. ¿Por qué router ID no creaba una IP alcanzable?','El Router-LSA de r1 (Link State ID y Advertising Router 1.1.1.1) incluyó la red stub 1.1.1.1/32 con métrica 0. r2 instaló 1.1.1.1/32 vía 10.1.2.1 por eth1, distancia administrativa 110 y métrica 10; host2 tuvo 3/3 respuestas al ping a 1.1.1.1. El router ID es un identificador del proceso OSPF, no una dirección que se asigne automáticamente a una interfaz. La prueba añadió explícitamente la dirección a la interfaz `lo` y su anuncio.')
q(14,'¿Qué sucede al apagar eth1 en r1 y reactivarla? ¿Hay ruta alternativa?','Antes, la vecindad estaba FULL, la ruta 10.1.3.0/24 tenía métrica 20 y el ping funcionaba. Al apagar eth1 de r1, la interfaz quedó DOWN, desapareció el vecino y la ruta remota, y host1 recibió “Destination Net Unreachable” (3/3 pérdidas). Al reactivar la interfaz, OSPF volvió a FULL, instaló de nuevo la ruta [110/20] y se recuperaron los pings en ambos sentidos. La topología tiene un único enlace entre routers; la recuperación fue reconvergencia del mismo camino, no conmutación a una ruta alternativa.')
q(15,'Compare vecindad y ping con 5/20 solo en r1 y luego en ambos routers; explique parámetros y retorno a 10/40.','Con 5/20 en r1 y 10/40 en r2, después de 45 s no hubo vecinos en las tablas, desaparecieron las rutas remotas y ambos pings dieron 100 % de pérdida. Los temporizadores Hello y Dead del enlace deben coincidir para formar/mantener la adyacencia. Después de fijar 5/20 en ambos extremos, FULL y las rutas regresaron y los pings fueron 3/3. Se quitaron las configuraciones explícitas de ambos temporizadores; el estado final muestra Hello 10 s y Dead 40 s. Tras la espera de elección/convergencia, FULL, rutas y pings quedaron restablecidos.')
q(16,'¿Qué demuestra el laboratorio y qué no permite concluir? Proponga una ampliación mínima.','El laboratorio demuestra configuración OSPFv2 en área 0, formación de vecinos, elección DR/BDR, intercambio de Router-/Network-LSA, instalación de rutas, efecto de costo, convergencia y recuperación ante cambios. La topología solo tiene un camino entre LAN, por lo que no permite evaluar selección entre rutas alternativas ni conmutación. Los tiempos y latencias medidos en contenedores no representan rendimiento de enlaces o equipos físicos. Para comparar dos caminos, añadiría un tercer router y un segundo enlace de tránsito para formar un triángulo entre r1, r2 y r3, conservando las LAN de los extremos y variando costos para observar la ruta elegida.')

doc.add_heading('Capturas de pantalla para insertar', level=1)
para('El documento no contiene capturas recreadas. Inserte imágenes tomadas de la aplicación o terminal mostrando el estado real; los registros en .txt sirven para reproducir los resultados, pero no sustituyen las capturas exigidas por la guía. No se conservó una captura de la prueba previa de la pregunta 3.')
figs=[('Figura 1','Estado base FULL/DR-BDR, rutas OSPF en ambos routers, pings bidireccionales y traceroute','5 a 8'),('Figura 2','Proceso OSPF detenido en r1: ruta ausente y Destination Net Unreachable; recuperación posterior','9'),('Figura 3','Configuración persistida tras `--force-recreate`, vecino FULL, ruta remota y ping exitoso','10'),('Figura 4','Rutas antes/con costo 100/restaurado, distinguiendo AD 110 de métricas 20 y 110','12'),('Figura 5','Router-LSA con stub 1.1.1.1/32, ruta en r2 y ping desde host2','13'),('Figura 6','eth1 de r1 DOWN con pérdida de ruta/ping y estado recuperado tras no shutdown','14'),('Figura 7','Temporizadores 5/20 solo en r1 (vecindad/ping caídos), luego en ambos (FULL/ping) y retorno 10/40','15'),('Figura 8','Wireshark con `ospf.pcap`, filtro `ospf` y lista de tipos Hello, DBD, LSR, LSU y LSAck','11'),('Figura 9','Salida original previa a OSPF hacia 10.1.3.10; solo si existe la captura auténtica','3')]
t=doc.add_table(rows=1,cols=3); t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.style='Table Grid'
for c,txt in zip(t.rows[0].cells,['Figura','Contenido de la captura real','Preguntas']): set_cell_text(c,txt,True,(255,255,255)); shade(c,'233B53')
for row in figs:
    cells=t.add_row().cells
    for c,txt in zip(cells,row): set_cell_text(c,txt,size=8.7)
para('Antes de entregar: inserte las figuras disponibles en Word y compruebe que los textos de terminal sean legibles. La figura 9 no debe sustituirse por una reproducción posterior; si no existe la captura original, conserve la aclaración de la respuesta 3.')

doc.add_heading('Archivos de evidencia', level=1)
para('Los registros y archivos de configuración se guardaron en la subcarpeta evidencias de labs/ospf-docker. Entre ellos: 00_estado_inicial_*.txt, 04_conectividad_y_estado_base.txt, 05_dependencia_proceso_ospf_repeticion.txt, 06b_persistencia_convergida.txt, 08_experimento_costo.txt, 09_experimento_loopback.txt, 10_pcap_decodificacion.txt, 11_caida_recuperacion_enlace.txt, 12_temporizadores_solo_r1.txt, 13_temporizadores_ambos_5_20.txt y 15_convergencia_final.txt. Las configuraciones entregables son r1-final.conf y r2-final.conf; la captura de paquetes es ospf.pcap.')
para('Guía del docente: Laboratorio_OSPF_Docker_Estudiantes, versión 1.0, 6 de noviembre de 2026. https://docs.google.com/document/d/16vlfZiCfBni-eN5oOkNRDYvGM1uBbUNU22AER9GsolQ/edit')

# Avoid splitting rows and keep table headings readable
for table in doc.tables:
    for row in table.rows:
        trPr=row._tr.get_or_add_trPr(); cant=OxmlElement('w:cantSplit'); trPr.append(cant)
    if table.rows:
        trPr=table.rows[0]._tr.get_or_add_trPr(); rep=OxmlElement('w:tblHeader'); rep.set(qn('w:val'),'true'); trPr.append(rep)

doc.core_properties.title='Laboratorio OSPF con Docker'
doc.core_properties.subject='Respuestas y resultados del laboratorio de OSPF con Docker Compose y FRRouting'
doc.core_properties.author=''
doc.save(out)
print(out)
