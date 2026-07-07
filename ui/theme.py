"""
ui/theme.py

Sistema de modo oscuro / claro para la app. Streamlit no permite cambiar
su tema nativo en caliente de forma sencilla, asi que inyectamos CSS
propio sobre variables de color, controlado por un interruptor en la
barra lateral y guardado en la configuracion del usuario.
"""

import streamlit as st

PALETTES = {
    "dark": {
        "bg": "#0B1712",
        "surface": "#101F19",
        "surface_2": "#16281F",
        "ink": "#EDF3EE",
        "ink_soft": "#9FB2A7",
        "line": "#223A2E",
        "primary": "#3FA47F",
        "gold": "#D8B872",
        "danger": "#D98A7A",
    },
    "light": {
        "bg": "#F4F6F2",
        "surface": "#FFFFFF",
        "surface_2": "#EAEEE7",
        "ink": "#0E1D17",
        "ink_soft": "#4B5A52",
        "line": "#DCE3DA",
        "primary": "#1F6F54",
        "gold": "#B8934A",
        "danger": "#A34B3F",
    },
}


def inject_theme(theme: str = "dark") -> None:
    """Inyecta CSS para modo oscuro/claro sobre los componentes de Streamlit."""
    p = PALETTES.get(theme, PALETTES["dark"])

    css = f"""
    <style>
    .stApp {{
        background-color: {p['bg']};
        color: {p['ink']};
    }}
    section[data-testid="stSidebar"] {{
        background-color: {p['surface']};
        border-right: 1px solid {p['line']};
    }}
    div[data-testid="stMetric"] {{
        background-color: {p['surface']};
        border: 1px solid {p['line']};
        border-radius: 14px;
        padding: 12px 16px;
    }}
    div[data-testid="stMetricLabel"] {{
        color: {p['ink_soft']} !important;
    }}
    .stButton > button {{
        background-color: {p['primary']};
        color: white;
        border-radius: 10px;
        border: none;
    }}
    .stButton > button:hover {{
        opacity: 0.9;
        color: white;
    }}
    div[data-testid="stExpander"], div[data-testid="stDataFrame"] {{
        border: 1px solid {p['line']};
        border-radius: 14px;
    }}
    hr {{
        border-color: {p['line']};
    }}
    .mgp-badge {{
        display: inline-block;
        background: {p['surface_2']};
        color: {p['gold']};
        border-radius: 999px;
        padding: 2px 10px;
        font-size: 12px;
        font-weight: 600;
    }}

    /* --- Ajustes responsive para movil --- */
    @media (max-width: 640px) {{
        .block-container {{
            padding-left: 1rem !important;
            padding-right: 1rem !important;
            padding-top: 1.5rem !important;
        }}
        div[data-testid="stMetric"] {{
            padding: 8px 10px;
        }}
        div[data-testid="stMetricValue"] {{
            font-size: 1.1rem !important;
        }}
        h1 {{
            font-size: 1.5rem !important;
        }}
        .js-plotly-plot {{
            touch-action: pan-y;
        }}
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)


def chart_colors(theme: str = "dark") -> dict:
    """Colores a usar dentro de los graficos Plotly segun el tema activo."""
    p = PALETTES.get(theme, PALETTES["dark"])
    return {
        "bg": p["surface"],
        "grid": p["line"],
        "text": p["ink"],
        "primary": p["primary"],
        "gold": p["gold"],
        "danger": p["danger"],
        "up": p["primary"],
        "down": p["danger"],
    }
