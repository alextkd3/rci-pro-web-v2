from __future__ import annotations
from datetime import datetime
from html import escape
from typing import Any
import json
import pandas as pd

def flatten_results(results: dict[str, Any]) -> pd.DataFrame:
    rows = []
    for module, value in results.items():
        if isinstance(value, dict):
            for key, item in value.items():
                rows.append({"Módulo": module, "Variable": key, "Valor": item})
        else:
            rows.append({"Módulo": "general", "Variable": module, "Valor": value})
    return pd.DataFrame(rows)

def project_json(project: dict[str, Any], results: dict[str, Any]) -> bytes:
    package = {
        "metadata": {
            **project,
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "application": "RCI PRO Web V2.0.0"
        },
        "results": results
    }
    return json.dumps(package, ensure_ascii=False, indent=2).encode("utf-8")

def html_report(project: dict[str, Any], results: dict[str, Any]) -> bytes:
    modules = [
        ("Rociadores", results.get("sprinkler", {})),
        ("Montantes", results.get("standpipe", {})),
        ("Demanda", results.get("demand", {})),
        ("Reserva", results.get("storage", {})),
        ("Bomba", results.get("pump", {})),
    ]
    def row(label, value):
        return f"<tr><td>{escape(str(label))}</td><td>{escape(str(value))}</td></tr>"
    tables = []
    observations = []
    for title, data in modules:
        if not data:
            continue
        body = "".join(row(k, v) for k, v in data.items() if k != "observations")
        tables.append(f"<h2>{title}</h2><table>{body}</table>")
        for item in data.get("observations", []):
            observations.append(f"<li><b>{title}:</b> {escape(str(item))}</li>")
    html = f"""
    <!doctype html>
    <html lang="es">
    <head>
      <meta charset="utf-8">
      <title>Memoria RCI PRO Web V2</title>
      <style>
        body {{font-family:Arial,sans-serif;margin:34px;color:#262626;}}
        header {{background:#17365D;color:white;padding:22px;border-radius:10px;}}
        h1 {{margin:0;}} h2 {{color:#17365D;margin-top:28px;}}
        table {{border-collapse:collapse;width:100%;margin-bottom:18px;}}
        td {{border:1px solid #d9e2f3;padding:7px;vertical-align:top;}}
        td:first-child {{font-weight:bold;width:42%;background:#f4f8fb;}}
        .warning {{background:#fff2cc;padding:14px;border-radius:8px;}}
        footer {{margin-top:32px;font-size:12px;color:#666;}}
      </style>
    </head>
    <body>
      <header>
        <h1>RCI PRO Web V2 — memoria preliminar</h1>
        <p>{escape(project.get("name","Proyecto"))}</p>
      </header>
      <p><b>Ubicación:</b> {escape(project.get("location",""))}</p>
      <p><b>Diseñador:</b> {escape(project.get("designer",""))}</p>
      <p><b>Fecha:</b> {datetime.now().strftime("%Y-%m-%d %H:%M")}</p>
      <div class="warning">
        Herramienta de apoyo. Los criterios, listados, ediciones contractuales y aprobación de la autoridad competente deben verificarse.
      </div>
      {''.join(tables)}
      <h2>Observaciones</h2>
      <ul>{''.join(observations) or '<li>Sin observaciones registradas por el prototipo.</li>'}</ul>
      <footer>Generado por RCI PRO Web V2.0.0.</footer>
    </body>
    </html>
    """
    return html.encode("utf-8")
