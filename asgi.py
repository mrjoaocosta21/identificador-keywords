"""Ponto de entrada ASGI para a publicação na Vercel."""

from pathlib import Path

import streamlit as st

app = st.App(Path(__file__).with_name("app.py"))
