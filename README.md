# RCI PRO Web V2.0.0

Versión visual ampliada de la aplicación web para memoria hidráulica preliminar de sistemas de protección contra incendios.

## Mejoras principales

- Curva densidad–área con punto seleccionado.
- Esquema automático del área remota y rociadores operativos.
- Composición gráfica de presión en montantes.
- Esquema conceptual del montante remoto.
- Comparación gráfica de demandas.
- Descomposición visual de la reserva.
- Curva de bomba con:
  - 0 % del caudal nominal: cierre;
  - 100 %: punto nominal;
  - 150 %: sobrecarga;
  - punto real de diseño.
- Comprobaciones visuales de cierre, nominal, sobrecarga y diseño.
- Esquema conceptual tanque/red → succión → bomba → descarga → sistema.
- Validación visual de módulos.
- Descarga JSON, CSV y memoria HTML.

## Ejecución local

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

## Publicación recomendada

Para conservar la V1 durante las pruebas:

1. Cree un repositorio público `rci-pro-web-v2`.
2. Suba el contenido de esta carpeta, dejando `app.py` en la raíz.
3. En Streamlit Community Cloud cree una nueva aplicación:
   - Repository: `alextkd3/rci-pro-web-v2`
   - Branch: `main`
   - Main file path: `app.py`
4. Use un subdominio como `rci-pro-web-v2-ajg`.

Cuando la V2 esté validada, puede reemplazar el contenido de la V1 o redirigir a los usuarios a la nueva URL.

## Advertencia técnica

Herramienta preliminar de apoyo. Debe validarse contra casos conocidos, curvas certificadas, listados de fabricante, ediciones contractuales y autoridad competente antes de uso profesional.
