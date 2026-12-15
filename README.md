# CMDB Audit Suite | Laboratorio de conciliación

Demo de portafolio en Python. Compara un inventario maestro y un inventario observado de equipos de TI. Todos los datos son inventados. El código fue escrito desde cero para esta demo, sin archivos ni integraciones de empresa.

## Cómo funciona

1. Lee dos CSV y reconoce `asset_id` o `inventory_id` como identificador.
2. Cruza por ID, compara nombres de equipo sin distinguir mayúsculas y separa duplicados antes de comparar.
3. Genera un CSV con una fila por ID, el resultado, los valores de ambas fuentes y qué verificar. No corrige ni cambia los inventarios originales.

## Ejecutar

Requiere Python 3. Sin paquetes adicionales. Desde esta carpeta:

```bash
python3 audit.py registro.csv observado.csv -o reporte_demo.csv
python3 -m unittest -v
```

Se puede usar `python` en lugar de `python3` si el sistema llama así al ejecutable.

## Qué muestra el ejemplo

| ID | Resultado | Qué se ve |
| --- | --- | --- |
| LAB-01 | Coincide | DEMO-A y demo-a equivalen |
| LAB-02 | Nombre diferente | El registro dice DEMO-B; lo observado dice DEMO-B2 |
| LAB-03 | Solo en el registro | No figura en el inventario observado |
| LAB-04 | Solo en lo observado | No figura en el registro |
| LAB-05 | ID duplicado | Dos filas observadas; requiere revisión antes de comparar |

El reporte incluido se genera con los dos CSV del ejemplo. Cada ID cuenta una sola vez; una fila duplicada no se fuerza a coincidir. Si falta una columna requerida, un ID o un hostname, la ejecución devuelve un error. Es una demo de conciliación local, no un conector a una CMDB real ni una API.
