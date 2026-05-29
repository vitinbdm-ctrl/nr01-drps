"""
NR-01 Diagnóstico de Riscos Psicossociais — Módulo de Lógica
"""

import io
import pandas as pd
import numpy as np

TOPIC_MAP = {
    "Tópico 01 - Assédio de qualquer natureza no trabalho": {
        "questions": [0, 1, 2, 3, 4],
        "inverted":  [False, True, True, False, True],
    },
    "Tópico 02 - Falta de suporte/apoio no trabalho": {
        "questions": [5, 6, 7, 8, 9],
        "inverted":  [True, True, True, True, True],
    },
    "Tópico 03 - Má gestão de mudanças organizacionais": {
        "questions": [10, 11, 12, 13],
        "inverted":  [False, True, False, True],
    },
    "Tópico 04 - Baixa clareza de papel/função": {
        "questions": [14, 15, 16, 17],
        "inverted":  [True, True, True, True],
    },
    "Tópico 05 - Baixas recompensas e reconhecimento": {
        "questions": [18, 19, 20],
        "inverted":  [True, True, False],
    },
    "Tópico 06 - Baixo controle no trabalho / Falta de autonomia": {
        "questions": [21, 22, 23, 24],
        "inverted":  [True, True, False, False],
    },
    "Tópico 07 - Baixa justiça organizacional": {
        "questions": [25, 26, 27, 28],
        "inverted":  [True, True, True, False],
    },
    "Tópico 08 - Eventos violentos ou traumáticos": {
        "questions": [29, 30, 31],
        "inverted":  [False, False, False],
    },
    "Tópico 09 - Baixa demanda no trabalho (Subcarga)": {
        "questions": [32, 33, 34, 35],
        "inverted":  [False, False, False, False],
    },
    "Tópico 10 - Excesso de demandas no trabalho (Sobrecarga)": {
        "questions": [36, 37, 38, 39],
        "inverted":  [False, False, False, True],
    },
    "Tópico 11 - Maus relacionamentos no local de trabalho": {
        "questions": [40, 41, 42],
        "inverted":  [False, False, True],
    },
    "Tópico 12 - Trabalho em condições de difícil comunicação": {
        "questions": [43, 44, 45, 46],
        "inverted":  [False, False, False, True],
    },
    "Tópico 13 - Trabalho remoto e isolado": {
        "questions": [47, 48, 49],
        "inverted":  [False, False, True],
    },
}

TOPICS = list(TOPIC_MAP.keys())

RISK_MATRIX = {
    ("Baixa", "Baixa"): "Baixo",
    ("Baixa", "Média"): "Baixo",
    ("Baixa", "Alta"):  "Médio",
    ("Média", "Baixa"): "Baixo",
    ("Média", "Média"): "Médio",
    ("Média", "Alta"):  "Alto",
    ("Alta",  "Baixa"): "Médio",
    ("Alta",  "Média"): "Alto",
    ("Alta",  "Alta"):  "Crítico",
}

RISK_ORDER   = ["Baixo", "Médio", "Alto", "Crítico"]
RISK_COLORS  = {"Baixo": "#2ecc71", "Médio": "#f1c40f", "Alto": "#e67e22", "Crítico": "#e74c3c"}
GRAV_COLORS  = {"Baixa": "#2ecc71", "Média": "#f1c40f", "Alta": "#e74c3c"}
PROB_LABELS  = {1: "Baixa", 2: "Média", 3: "Alta"}


def normalize_score(val: float) -> float:
    if pd.isna(val):
        return np.nan
    val = float(val)
    val = max(0.0, min(4.0, val))
    return 1.0 + (val / 4.0) * 2.0


def invert_score(score: float) -> float:
    if pd.isna(score):
        return np.nan
    return 4.0 - score


def classify_gravity(mean_score: float) -> str:
    if pd.isna(mean_score):
        return "Sem dados"
    if mean_score <= 1.5:
        return "Baixa"
    elif mean_score <= 2.5:
        return "Média"
    else:
        return "Alta"


def _try_read_excel(file_bytes: bytes, sheet=None, header=3):
    kw = {"header": header}
    if sheet:
        kw["sheet_name"] = sheet
    return pd.read_excel(io.BytesIO(file_bytes), **kw)


def load_forms_data(file) -> pd.DataFrame:
    """Lê o arquivo (Excel ou CSV) e retorna DataFrame limpo com colunas nomeadas."""
    is_csv = hasattr(file, "name") and str(file.name).lower().endswith(".csv")

    if hasattr(file, "read"):
        file_bytes = file.read()
    else:
        file_bytes = file

    raw = None
    if is_csv:
        for h in [0, 1, 2, 3]:
            try:
                candidate = pd.read_csv(io.BytesIO(file_bytes), header=h)
                if any("setor" in str(c).lower() for c in candidate.columns):
                    raw = candidate
                    break
            except Exception:
                continue
    else:
        sheet_names = ["Dados do Forms", "Dados do forms", "Forms", "Sheet1", None]
        for sheet in sheet_names:
            for h in [3, 0, 1, 2, 4]:
                try:
                    candidate = _try_read_excel(file_bytes, sheet=sheet, header=h)
                    if any("setor" in str(c).lower() for c in candidate.columns):
                        raw = candidate
                        break
                except Exception:
                    continue
            if raw is not None:
                break

    if raw is None:
        raise ValueError(
            "Coluna 'Setor' não encontrada. "
            "Verifique se o arquivo está no formato correto do modelo NR-01."
        )

    setor_col = next(col for col in raw.columns if "setor" in str(col).lower())
    raw = raw.dropna(subset=[setor_col])
    raw = raw[raw[setor_col].astype(str).str.strip().str.len() > 0]

    all_cols = list(raw.columns)
    setor_idx = all_cols.index(setor_col)
    q_cols = all_cols[setor_idx + 1: setor_idx + 51]

    if len(q_cols) < 50:
        raise ValueError(
            f"Esperadas 50 colunas de perguntas após 'Setor', encontradas {len(q_cols)}.\n"
            "Verifique se o arquivo contém todas as 50 questões."
        )

    df = raw[[setor_col] + q_cols].copy()
    df.columns = ["Setor"] + [f"Q{i:02d}" for i in range(1, 51)]
    df["Setor"] = df["Setor"].astype(str).str.strip()

    for col in df.columns[1:]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    return df


def compute_corrected(df: pd.DataFrame) -> pd.DataFrame:
    result = df[["Setor"]].copy()
    inverted_set = set()
    for topic, info in TOPIC_MAP.items():
        for qi, inv in zip(info["questions"], info["inverted"]):
            if inv:
                inverted_set.add(qi)

    for i in range(50):
        col = f"Q{i+1:02d}"
        norm = df[col].apply(normalize_score)
        corr_col = f"C_{col}"
        if i in inverted_set:
            result[corr_col] = norm.apply(invert_score)
        else:
            result[corr_col] = norm

    return result


def topic_summary(corrected: pd.DataFrame, sector_filter: str = None) -> pd.DataFrame:
    df = corrected.copy()
    if sector_filter and sector_filter != "Todos":
        df = df[df["Setor"] == sector_filter]

    rows = []
    for topic, info in TOPIC_MAP.items():
        cols = [f"C_Q{(qi+1):02d}" for qi in info["questions"]]
        available = [c for c in cols if c in df.columns]
        vals = df[available].values.flatten()
        vals = vals[~np.isnan(vals)]
        mean_g = float(np.mean(vals)) if len(vals) > 0 else np.nan
        rows.append({
            "Tópico": topic,
            "Média Gravidade": round(mean_g, 2),
            "Classificação Gravidade": classify_gravity(mean_g),
        })
    return pd.DataFrame(rows)


def apply_risk_matrix(summary: pd.DataFrame, probabilities: dict) -> pd.DataFrame:
    df = summary.copy()
    df["Prob. Label"] = df["Tópico"].map(
        lambda t: PROB_LABELS.get(probabilities.get(t, 1), "Baixa")
    )
    df["Nível de Risco"] = df.apply(
        lambda r: RISK_MATRIX.get((r["Classificação Gravidade"], r["Prob. Label"]), "Sem dados"),
        axis=1,
    )
    return df
