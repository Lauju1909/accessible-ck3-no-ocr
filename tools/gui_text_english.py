"""Textos propios de la interfaz generada en inglés: el catálogo de referencia (gui_text.py).

Cada clave se escribe como AAC_<clave> en localization/<idioma>/aac_ui_l_<idioma>.yml. Los espacios y la
puntuación de los extremos forman parte del texto. Lo que ya existe en la localización del juego (conceptos como
el oro o el prestigio) se pide al juego con su propia clave y no está aquí.
"""

TEXTS = {
    # Números (gui_expr): separador decimal y edad.
    'decimal': '.',
    'year': ' year',
    'years': ' years',
    # Comunes.
    'of': ' of ',
    'no_info': 'No additional information.',
    'per_month': ' per month',
    # Resumen de campaña (Alt+Z, campaign_summary.py).
    'level_critical': '. Critical level',
    'level_low': '. Low level',
    'above_limit': '. Above the limit',
    'army_quality': '. Army quality: ',
    'quality_level': ', level ',
    'exceeded': '. Exceeded',
    'date': 'Date: ',
    'speed': 'Speed ',
    'paused': 'Paused',
    'paused_event': 'Paused by an event. ',
    'paused_succ': 'Paused for the succession',
    'running': 'Running',
}
