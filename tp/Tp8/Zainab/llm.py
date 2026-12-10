"""Transforme le message d'un technicien en incident vérifié."""

import json
import sys
from collections.abc import Callable
from typing import Literal

import httpx
from pydantic import BaseModel, Field, ValidationError

from maintai.config import get_settings

LLM = Callable[[str], str]


class Incident(BaseModel):
    """Le formulaire que le LLM doit remplir."""

    machine: str
    symptome: Literal["surchauffe", "vibration", "bruit", "fuite", "arret", "autre"]
    urgence: int = Field(ge=1, le=3)
    temperature_c: float | None = Field(default=None, ge=-20, le=150)


def ollama(consigne: str, schema: dict | None = None) -> str:
    """Envoie la consigne à Ollama et renvoie le texte de sa réponse."""
    s = get_settings()
    corps = {
        "model": s.llm_model,
        "stream": False,
        "options": {"temperature": 0},
        "messages": [{"role": "user", "content": consigne}],
    }
    if schema is not None:
        corps["format"] = schema

    r = httpx.post(f"{s.llm_url}/api/chat", json=corps, timeout=120)
    r.raise_for_status()
    return r.json()["message"]["content"]


def ollama_incident(consigne: str) -> str:
    """Appelle Ollama avec le schéma du formulaire Incident."""
    return ollama(consigne, schema=Incident.model_json_schema())


def extraire_incident(message: str, llm: LLM) -> Incident:
    """Vérifie la réponse et demande une correction si nécessaire."""
    consigne = (
        "Extrais l'incident de ce message de technicien. Réponds uniquement en JSON "
        f"avec les champs machine, symptome, urgence (1 à 3), temperature_c.\n\n{message}"
    )

    for essai in range(2):
        brut = llm(consigne)
        try:
            return Incident.model_validate_json(brut)
        except ValidationError as err:
            if essai == 1:
                raise ValueError("Le LLM n'a pas produit de JSON valide") from err

            erreur = err.errors()[0]["msg"]
            consigne += f"\n\nRéponse invalide : {erreur}\nCorrige le JSON."


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print('Usage : python -m maintai.llm "message du technicien"')
        return 2

    incident = extraire_incident(" ".join(argv), ollama_incident)
    print(json.dumps(incident.model_dump(), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())