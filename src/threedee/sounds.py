"""The sounds a thing makes: added by a person from a WAV file, kept by what the thing is, and matched to a model's own
movements when the model is shown or exported. The actions are the ones a game animates
(`strata_python.model3d.animation.ACTIONS`), which also pick the clip."""

import os
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session
from strata_python.contracts import ApiModel
from strata_python.model3d import animation, gltf, sound

from threedee import settings
from threedee.models import Model, Sound


class SoundOut(ApiModel):
    """One sound of a model's thing. Its file is at `/api/sounds/{id}.wav`."""

    id: int
    action: str
    at: float
    clip: str  # this model's movement it goes with, by its name in the file; empty when the model has none for it
    source: str
    licence: str


def add(db: Session, model_id: int, action: str, data: bytes, source: str, licence: str, at: float = 0) -> int:
    """Keeps `data` as a sound of model `model_id`'s thing, and returns its id; the same one again is not doubled."""
    m = _model(db, model_id)
    if action not in animation.ACTIONS:
        raise ValueError(f"There is no action {action!r}; the actions are {', '.join(animation.ACTIONS)}.")
    if not 0 <= at <= 60:
        raise ValueError("The time must be from 0 to 60 seconds.")
    if not source.strip() or not licence.strip():
        raise ValueError("Say where the sound came from and what licence it has.")
    sound.read(data)  # refuse now what could not be exported later
    sha = settings.files().put(data, ".wav")
    found = db.scalars(
        select(Sound).where(
            Sound.concept_id == m.concept_id, Sound.action == action, Sound.at == at, Sound.sha256 == sha
        )
    ).first()
    if found is None:
        found = Sound(
            concept_id=m.concept_id, action=action, at=at, sha256=sha, source=source.strip(), licence=licence.strip()
        )
        db.add(found)
        db.flush()
    return found.id


def remove(db: Session, sound_id: int) -> None:
    """Forgets a sound. The file stays: another sound may be the same bytes."""
    db.delete(_sound(db, sound_id))
    db.flush()


def path(db: Session, sound_id: int) -> str:
    """The sound's file. KeyError (a 404) when there is no such sound or its file was not restored."""
    found = settings.files().path(_sound(db, sound_id).sha256, ".wav")
    if not os.path.isfile(found):
        raise KeyError("The sound's file is not in the library's folder; add it again.")
    return found


def of_model(db: Session, model_id: int, clips: list[str]) -> list[SoundOut]:
    """The sounds of the model's thing, each with the one of `clips` it goes with."""
    out: list[SoundOut] = []
    for s in _rows(db, _model(db, model_id).concept_id):
        clip = animation.clip_for(s.action, clips, {})
        out.append(
            SoundOut(
                id=s.id,
                action=s.action,
                at=s.at,
                clip="" if clip is None else clips[clip],
                source=s.source,
                licence=s.licence,
            )
        )
    return out


def takes(db: Session, model_id: int) -> dict[str, list[bytes]]:
    """Each action's sounds as bytes, for an export. A sound whose file is missing is an error, not a silent gap."""
    out: dict[str, list[bytes]] = {}
    for s in _rows(db, _model(db, model_id).concept_id):
        out.setdefault(s.action, []).append(Path(path(db, s.id)).read_bytes())
    return out


def clip_names(glb: str) -> list[str]:
    """The movements in a model's file, in its order; none when the file cannot be read."""
    try:
        doc: dict[str, Any] = gltf.split_glb(Path(glb).read_bytes())[0]
        return [str(a.get("name", "")) for a in doc.get("animations", [])]
    except (OSError, gltf.ModelError):
        return []


def _rows(db: Session, concept_id: int) -> list[Sound]:
    return list(db.scalars(select(Sound).where(Sound.concept_id == concept_id).order_by(Sound.action, Sound.id)))


def _model(db: Session, model_id: int) -> Model:
    found = db.get(Model, model_id)
    if found is None:
        raise KeyError(f"There is no model {model_id}.")
    return found


def _sound(db: Session, sound_id: int) -> Sound:
    found = db.get(Sound, sound_id)
    if found is None:
        raise KeyError(f"There is no sound {sound_id}.")
    return found
