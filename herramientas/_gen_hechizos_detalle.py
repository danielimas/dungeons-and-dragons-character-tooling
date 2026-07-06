# -*- coding: utf-8 -*-
"""Genera guías de hechizos con descripciones completas desde el SRD 2024."""
import argparse
import json
import logging
import re
import sys
import time
from pathlib import Path

try:
    from deep_translator import GoogleTranslator

    TRANSLATOR = GoogleTranslator(source="en", target="es")
    HAS_TRANSLATOR = True
except ImportError:
    TRANSLATOR = None
    HAS_TRANSLATOR = False

SRD_PATH = Path(
    r"C:\Users\daniel\.cursor\projects\c-Users-daniel-Documents-dnd-characters\agent-tools\09eeda71-6c47-4acc-9d20-44e4b0e6acc5.txt"
)
OUT_DIR = Path(__file__).parent / "hechizos"
CACHE_PATH = Path(__file__).parent / "_spell_translate_cache.json"
HECHIZOS_MD = OUT_DIR / "hechizos.md"

log = logging.getLogger("gen_hechizos")


def configurar_logging(nivel: str) -> None:
    """Configura el registro en español para la salida estándar."""
    niveles = {
        "debug": logging.DEBUG,
        "info": logging.INFO,
        "aviso": logging.WARNING,
        "warning": logging.WARNING,
        "error": logging.ERROR,
    }
    logging.basicConfig(
        level=niveles.get(nivel, logging.INFO),
        format="[%(levelname)s] %(message)s",
        stream=sys.stdout,
        force=True,
    )
    log.debug("Registro configurado con nivel: %s", nivel)

SCHOOL_ES = {
    "Abjuration": "Abjuración",
    "Conjuration": "Conjuración",
    "Divination": "Adivinación",
    "Enchantment": "Encantamiento",
    "Evocation": "Evocación",
    "Illusion": "Ilusión",
    "Necromancy": "Nigromancia",
    "Transmutation": "Transmutación",
}

CASTING_TIME_ES = {
    "Action": "Acción",
    "Bonus Action": "Acción adicional",
    "Reaction": "Reacción",
    "1 minute": "1 minuto",
    "10 minutes": "10 minutos",
    "1 hour": "1 hora",
    "8 hours": "8 horas",
    "24 hours": "24 horas",
}

DURATION_ES = {
    "Instantaneous": "Instantáneo",
    "Concentration": "Concentración",
    "Special": "Especial",
}

RANGE_ES = {
    "Self": "Personal",
    "Touch": "Toque",
    "Sight": "Vista",
    "Unlimited": "Ilimitado",
    "Special": "Especial",
}

# Entradas de hechizos.md sin nombre inglés entre paréntesis → clave SRD en inglés
SPANISH_ONLY_NAMES = {
    "Acid Splash": "Chispa Ácida",
    "Prestidigitation": "Prestidigitación",
    "Thaumaturgy": "Taumaturgia",
    "Create or Destroy Water": "Crear o Destruir Agua",
    "Detect Evil and Good": "Detectar el Mal y el Bien",
    "Detect Magic": "Detectar Magia",
    "Detect Poison and Disease": "Detectar Veneno y Enfermedad",
    "Floating Disk": "Disco Flotante",
    "Protection from Evil and Good": "Protección contra el Mal y el Bien",
    "Purify Food and Drink": "Purificar Comida y Bebida",
    "Shillelagh": "Bastón Encantado",
    "Augury": "Augurio",
    "Blindness/Deafness": "Ceguera/Sordera",
    "Enlarge/Reduce": "Agrandar/Reducir",
    "Detect Thoughts": "Detectar Pensamientos",
    "Create Food and Water": "Crear Comida y Agua",
    "Conjure Minor Elementals": "Convocar Elemental Menor",
    "Conjure Woodland Beings": "Convocar Seres del Bosque",
    "Control Water": "Control de Agua",
    "Aura of Life": "Aura de Vida",
    "Teleportation Circle": "Teletransporte en Círculo",
    "Antipathy/Sympathy": "Antipatía/Simpatía",
    "Forcecage": "Prisión",
    "Resurrection": "Resurrección",
    "Guardian of Faith": "Vínculo Custodio",
    "Arms of Hadar": "Tensar el Arco",
    "Sanctuary": "Saltar sobre las Sombras",
    "Locate Creature": "Rastrear",
    "Tasha's Hideous Laughter": "Nube Nociva de Tasha",
    "False Life": "Bendito Puño de Fuego",
    "Longstrider": "Fuerza de Búho",
    "Ensnaring Strike": "Golpe de Enredo",
    "Divine Smite": "Bendecir Arma",
    "Stoneskin": "Piel de Piedra",
    "Flesh to Stone": "Piel en Piedra",
    "Befuddlement": "Aturdimiento",
    "Commune": "Comunión",
    "Commune with Nature": "Comunión con la Naturaleza",
    "Glyph of Warding": "Piedra de Aviso",
    "Spirit Guardians": "Espíritu Guardián",
    "Bestow Curse": "Maldecir",
    "Death Ward": "Ancla de Vida",
    "Banishment": "Destierro",
    "Dominate Beast": "Dominar Bestia",
    "Charm Monster": "Encantar Monstruo",
    "Fire Shield": "Escudo de Fuego",
    "Fabricate": "Fabricar",
    "Arcane Eye": "Ojo Arcano",
    "Polymorph": "Polimorfar",
    "Dimension Door": "Puerta Dimensional",
    "Black Tentacles": "Tentáculos Negros",
    "Compulsion": "Compulsión",
    "Blight": "Plaga",
    "Divination": "Adivinación",
    "Faithful Hound": "Perro Fiel",
    "Antilife Shell": "Muralla Antivida",
    "Animate Objects": "Animar Objetos",
    "Contact Other Plane": "Contactar Otro Plano",
    "Contagion": "Contagio",
    "Awaken": "Despertar",
    "Dominate Person": "Dominar Persona",
    "Flame Strike": "Golpe Llameante",
    "Conjure Elemental": "Invocar Elemental",
    "Wall of Force": "Muro de Fuerza",
    "Wall of Stone": "Muro de Piedra",
    "Cloudkill": "Nube Pestilente",
    "Dream": "Sueño",
    "Creation": "Creación",
    "Blade Barrier": "Barrera de Espadas",
    "Chain Lightning": "Relámpago en Cadena",
    "Circle of Death": "Círculo de Muerte",
    "Contingency": "Contingencia",
    "Conjure Fey": "Convocar Hada",
    "Create Undead": "Crear No-Muerto",
    "Disintegrate": "Desintegrar",
    "Find the Path": "Encontrar el Camino",
    "Globe of Invulnerability": "Globo de Invulnerabilidad",
    "Eyebite": "Ojo Maligno",
    "True Seeing": "Verdadera Vista",
    "Delayed Blast Fireball": "Bola de Fuego Retardada",
    "Conjure Celestial": "Convocar Celestial",
    "Finger of Death": "Dedo de la Muerte",
    "Arcane Sword": "Espada Arcana",
    "Etherealness": "Etereidad",
    "Divine Word": "Palabra Divina",
    "Regenerate": "Regeneración",
    "Fire Storm": "Tormenta de Fuego",
    "Antimagic Field": "Campo Antimagia",
    "Clone": "Clon",
    "Control Weather": "Control del Clima",
    "Demiplane": "Demiplano",
    "Dominate Monster": "Dominar Monstruo",
    "Animal Shapes": "Formas Animales",
    "Earthquake": "Terremoto",
    "Mass Heal": "Curación Máxima",
    "Wish": "Deseo",
    "Meteor Swarm": "Meteoro",
    "Astral Projection": "Proyección Astral",
    "Gate": "Puerta",
    "Time Stop": "Tiempo Detenido",
    "True Resurrection": "Verdadera Resurrección",
}

# Variantes de nombre SRD → clave canónica para búsqueda en el mapa
NAME_ALIASES = {
    "pass without trace": "Pass Without Trace",
    "tenser's floating disk": "Floating Disk",
}

CLASS_META = {
    "Bard": {
        "title": "Bardo",
        "file": "bard.md",
        "link_class": "../clases/bard.md",
        "summary": "Magia preparada de la lista de bardo; versátil en apoyo, control y daño. A partir del nivel 10, Secretos mágicos amplía tu lista con conjuros de bardo, clérigo, druida o mago.",
        "casting": """**Tipo:** lanzador completo (espacios de nivel 1–9).
**Preparación:** eliges hechizos de la lista de bardo; al **subir de nivel de bardo** puedes cambiar uno.
**Recuperación de espacios:** descanso largo.
**Trucos:** empiezas con 2; aprendes más en niveles 4 y 10.
**Foco:** instrumento musical.
**CD de conjuros:** 8 + competencia + Carisma.""",
        "sheet": """- Característica de lanzamiento: Carisma.
- Trucos conocidos (según nivel).
- Hechizos preparados (según nivel).
- Espacios de conjuro por nivel.
- CD de conjuros y bonificador de ataque con conjuro.
- Dado de inspiración barda (recurso separado).""",
        "decisions": """Elige **2 trucos** y **4 hechizos de nivel 1** preparados de la lista de abajo.
Recomendados: Dancing Lights, Vicious Mockery (trucos); Charm Person, Color Spray, Dissonant Whispers, Healing Word (nivel 1).""",
        "slots_table": """| Nivel | Trucos | Preparados | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2 | 4 | 2 | — | — | — | — | — | — | — | — |
| 2 | 2 | 5 | 3 | — | — | — | — | — | — | — | — |
| 3 | 2 | 6 | 4 | 2 | — | — | — | — | — | — | — |
| 5 | 3 | 9 | 4 | 3 | 2 | — | — | — | — | — | — |
| 10 | 4 | 15 | 4 | 3 | 3 | 3 | 2 | — | — | — | — |
| 15 | 4 | 18 | 4 | 3 | 3 | 3 | 2 | 1 | 1 | 1 | — |
| 20 | 4 | 22 | 4 | 3 | 3 | 3 | 3 | 2 | 2 | 1 | 1 |""",
        "tips": "Prioriza Healing Word o similar para rescates, un control (Dissonant Whispers, Sleep) y daño de área si el grupo carece de él. Recuerda que desde nivel 10 puedes tomar conjuros de otras listas al aumentar preparados.",
    },
    "Cleric": {
        "title": "Clérigo",
        "file": "cleric.md",
        "link_class": "../clases/cleric.md",
        "summary": "Magia divina preparada con fuerte curación, protección y utilidad. El dominio (nivel 3) añade hechizos siempre preparados.",
        "casting": """**Tipo:** lanzador completo (espacios 1–9).
**Preparación:** eliges de la lista de clérigo; cambias **toda** la lista al terminar descanso largo.
**Recuperación de espacios:** descanso largo.
**Trucos:** 3 al inicio; más en niveles 4 y 10.
**Foco:** símbolo sagrado.
**CD de conjuros:** 8 + competencia + Sabiduría.""",
        "sheet": """- Característica de lanzamiento: Sabiduría.
- Trucos, preparados y espacios por nivel.
- CD de conjuros.
- Hechizos de dominio siempre preparados (desde nivel 3).
- Usos de Canalizar Divinidad (desde nivel 2).""",
        "decisions": """Elige **3 trucos** y **4 hechizos de nivel 1** preparados.
Recomendados: Guidance, Sacred Flame, Thaumaturgy; Bless, Cure Wounds, Guiding Bolt, Shield of Faith.""",
        "slots_table": """| Nivel | Trucos | Preparados | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 3 | 4 | 2 | — | — | — | — | — | — | — | — |
| 3 | 3 | 6 | 4 | 2 | — | — | — | — | — | — | — |
| 5 | 4 | 9 | 4 | 3 | 2 | — | — | — | — | — | — |
| 9 | 4 | 14 | 4 | 3 | 3 | 3 | 1 | — | — | — | — |
| 15 | 5 | 18 | 4 | 3 | 3 | 3 | 2 | 1 | 1 | 1 | — |
| 20 | 5 | 22 | 4 | 3 | 3 | 3 | 3 | 2 | 2 | 1 | 1 |""",
        "tips": "Cure Wounds y Bless son pilares en nivel 1. Guidance es excelente fuera de combate. Prepara siempre algún daño a distancia (Sacred Flame) por si te quedas sin espacios.",
    },
    "Druid": {
        "title": "Druida",
        "file": "druid.md",
        "link_class": "../clases/druid.md",
        "summary": "Magia primal de naturaleza: control, curación, transformación y utilidad. Speak with Animals viene gratis por Druidico.",
        "casting": """**Tipo:** lanzador completo (espacios 1–9).
**Preparación:** de la lista de druida; cambias toda la lista tras descanso largo.
**Recuperación de espacios:** descanso largo.
**Trucos:** 2 al inicio; más en 4 y 10.
**Foco:** foco druidico.
**CD de conjuros:** 8 + competencia + Sabiduría.
**Extra:** Speak with Animals siempre preparado (no cuenta contra preparados).""",
        "sheet": """- Característica de lanzamiento: Sabiduría.
- Trucos, preparados, espacios y CD.
- Speak with Animals anotado aparte.
- Formas salvaje y usos (desde nivel 2).""",
        "decisions": """Elige **2 trucos** y **4 hechizos de nivel 1** preparados.
Recomendados: Druidcraft, Produce Flame; Animal Friendship, Cure Wounds, Faerie Fire, Thunderwave.""",
        "slots_table": """| Nivel | Trucos | Preparados | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2 | 4 | 2 | — | — | — | — | — | — | — | — |
| 3 | 2 | 6 | 4 | 2 | — | — | — | — | — | — | — |
| 5 | 3 | 9 | 4 | 3 | 2 | — | — | — | — | — | — |
| 9 | 3 | 14 | 4 | 3 | 3 | 3 | 1 | — | — | — | — |
| 15 | 4 | 18 | 4 | 3 | 3 | 3 | 2 | 1 | 1 | 1 | — |
| 20 | 4 | 22 | 4 | 3 | 3 | 3 | 3 | 2 | 2 | 1 | 1 |""",
        "tips": "Faerie Fire ayuda mucho al grupo en combate. Entangle y Thunderwave controlan oleadas. Confirma con tu DM la regla de armadura metálica.",
    },
    "Paladin": {
        "title": "Paladín",
        "file": "paladin.md",
        "link_class": "../clases/paladin.md",
        "summary": "Magia divina limitada pero potente: buffs, curación y golpes divinos. Solo espacios hasta nivel 5.",
        "casting": """**Tipo:** semi-lanzador (espacios máximo **nivel 5**).
**Preparación:** según columna *Preparados* de la tabla; cambias **1** hechizo tras descanso largo.
**Recuperación de espacios:** descanso largo.
**Trucos:** ninguno por defecto; Guerrero bendito (nivel 2) da 2 trucos de clérigo.
**Foco:** símbolo sagrado.
**CD de conjuros:** 8 + competencia + Carisma.""",
        "sheet": """- Característica de lanzamiento: Carisma.
- Hechizos preparados y espacios (máx. nivel 5).
- CD de conjuros.
- Divine Smite siempre preparado (nivel 2).
- Reserva de Imposición de manos.""",
        "decisions": """Elige **2 hechizos de nivel 1** preparados (sin trucos al inicio).
Recomendados: Heroism, Searing Smite, Bless, Cure Wounds, Shield of Faith.""",
        "slots_table": """| Nivel | Preparados | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 2 | 2 | — | — | — | — |
| 3 | 4 | 3 | — | — | — | — |
| 5 | 6 | 4 | 2 | — | — | — |
| 9 | 9 | 4 | 3 | 2 | — | — |
| 11 | 10 | 4 | 3 | 3 | — | — |
| 17 | 14 | 4 | 3 | 3 | 3 | 1 |
| 20 | 15 | 4 | 3 | 3 | 3 | 2 |""",
        "tips": "Shield of Faith y Bless mejoran tu tanqueo. Searing Smite combina con ataques cuerpo a cuerpo. Los espacios son escasos: reserva curación para emergencias.",
    },
    "Ranger": {
        "title": "Explorador",
        "file": "ranger.md",
        "link_class": "../clases/ranger.md",
        "summary": "Magia primal de caza y supervivencia. Hunter's Mark siempre preparado con usos gratis. Espacios hasta nivel 5.",
        "casting": """**Tipo:** semi-lanzador (espacios máximo **nivel 5**).
**Preparación:** según columna *Preparados* de la tabla; cambias **1** hechizo tras descanso largo.
**Recuperación de espacios:** descanso largo.
**Trucos:** ninguno salvo Guerrero druida (nivel 2): 2 trucos de druida.
**Foco:** foco druidico.
**CD de conjuros:** 8 + competencia + Sabiduría.
**Extra:** Hunter's Mark siempre preparado; lanzamientos sin espacio según Enemigo favorecido.""",
        "sheet": """- Característica de lanzamiento: Sabiduría.
- Preparados, espacios y CD.
- Hunter's Mark y usos gratuitos por descanso largo.
- Trucos de Guerrero druida si aplica.""",
        "decisions": """Elige **2 hechizos de nivel 1** preparados.
Recomendados: Cure Wounds, Ensnaring Strike, Goodberry, Speak with Animals.""",
        "slots_table": """| Nivel | Preparados | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 2 | 2 | — | — | — | — |
| 3 | 4 | 3 | — | — | — | — |
| 5 | 6 | 4 | 2 | — | — | — |
| 9 | 9 | 4 | 3 | 2 | — | — |
| 11 | 10 | 4 | 3 | 3 | — | — |
| 17 | 14 | 4 | 3 | 3 | 3 | 1 |
| 20 | 15 | 4 | 3 | 3 | 3 | 2 |""",
        "tips": "Hunter's Mark define tu daño sostenido. Cure Wounds sigue siendo útil en campaña aunque cures menos que un clérigo.",
    },
    "Sorcerer": {
        "title": "Hechicero",
        "file": "sorcerer.md",
        "link_class": "../clases/sorcerer.md",
        "summary": "Magia innata con más trucos al inicio y metamagia desde nivel 2.",
        "casting": """**Tipo:** lanzador completo (espacios 1–9).
**Preparación:** de lista de hechicero; cambias **1** al subir de nivel de hechicero.
**Recuperación de espacios:** descanso largo.
**Trucos:** **4** al nivel 1; más en 4 y 10.
**Foco:** foco arcano.
**CD de conjuros:** 8 + competencia + Carisma.""",
        "sheet": """- Característica de lanzamiento: Carisma.
- Trucos, preparados, espacios, CD.
- Usos de Hechicería innata (nivel 1).
- Puntos de hechicería y metamagia (desde nivel 2).""",
        "decisions": """Elige **4 trucos** y **2 hechizos de nivel 1** preparados.
Recomendados: Light, Prestidigitation, Shocking Grasp, Sorcerous Burst; Burning Hands, Detect Magic.""",
        "slots_table": """| Nivel | Trucos | Preparados | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 4 | 2 | 2 | — | — | — | — | — | — | — | — |
| 3 | 4 | 4 | 4 | 2 | — | — | — | — | — | — | — |
| 5 | 5 | 6 | 4 | 3 | 2 | — | — | — | — | — | — |
| 9 | 5 | 10 | 4 | 3 | 3 | 3 | 1 | — | — | — | — |
| 15 | 6 | 14 | 4 | 3 | 3 | 3 | 2 | 1 | 1 | 1 | — |
| 20 | 6 | 18 | 4 | 3 | 3 | 3 | 3 | 2 | 2 | 1 | 1 |""",
        "tips": "Shocking Grasp evita ataques de oportunidad. Con solo 2 preparados en nivel 1, elige daño y utilidad.",
    },
    "Warlock": {
        "title": "Brujo",
        "file": "warlock.md",
        "link_class": "../clases/warlock.md",
        "summary": "Magia de pacto: pocos espacios de nivel alto y recuperación en descanso corto.",
        "casting": """**Tipo:** magia de pacto (espacios limitados, **todos del mismo nivel**).
**Preparación:** de lista de brujo; cambias **1** al subir de nivel de brujo.
**Recuperación de espacios:** descanso **corto y largo**.
**Trucos:** 2 al inicio; más en 4 y 10.
**Foco:** foco arcano.
**CD de conjuros:** 8 + competencia + Carisma.""",
        "sheet": """- Característica de lanzamiento: Carisma.
- Trucos, preparados, espacios y **nivel del espacio**.
- CD de conjuros.
- Invocaciones eldritch elegidas.""",
        "decisions": """Elige **2 trucos**, **2 hechizos de nivel 1** y **1 invocación**.
Recomendados: Eldritch Blast, Prestidigitation; Charm Person, Hex.""",
        "slots_table": """| Nivel | Trucos | Preparados | Espacios | Nivel del espacio |
| --- | --- | --- | --- | --- |
| 1 | 2 | 2 | 1 | 1 |
| 2 | 2 | 3 | 2 | 1 |
| 3 | 2 | 4 | 2 | 2 |
| 5 | 3 | 6 | 2 | 3 |
| 7 | 3 | 8 | 2 | 4 |
| 9 | 3 | 10 | 2 | 5 |
| 11 | 4 | 11 | 3 | 5 |
| 17 | 4 | 14 | 4 | 5 |
| 20 | 4 | 15 | 4 | 5 |""",
        "tips": "Eldritch Blast + Agonizing Blast (nivel 2) es el núcleo ofensivo. Hex multiplica daño contra un objetivo.",
    },
    "Wizard": {
        "title": "Mago",
        "file": "wizard.md",
        "link_class": "../clases/wizard.md",
        "summary": "La lista más amplia: libro de hechizos, preparación, rituales y recuperación arcana.",
        "casting": """**Tipo:** lanzador completo (espacios 1–9).
**Libro de hechizos:** empiezas con **6** de nivel 1; +2 al subir de nivel.
**Preparación:** solo lanzas preparados; cambias todos tras descanso largo.
**Recuperación de espacios:** descanso largo; **Recuperación arcana** en descanso corto (1/día).
**Trucos:** 3 al inicio; más en 4 y 10.
**Rituales:** Ritualista permite rituales del libro sin prepararlos.
**Foco:** foco arcano o libro.
**CD de conjuros:** 8 + competencia + Inteligencia.""",
        "sheet": """- Característica de lanzamiento: Inteligencia.
- Trucos, libro, preparados, espacios, CD.
- Recuperación arcana (¿usada hoy?).""",
        "decisions": """Elige **3 trucos**, **6 hechizos para el libro** y **4 preparados**.
Recomendados: Detect Magic, Feather Fall, Mage Armor, Magic Missile, Sleep, Thunderwave.""",
        "slots_table": """| Nivel | Trucos | Preparados | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 3 | 4 | 2 | — | — | — | — | — | — | — | — |
| 3 | 3 | 6 | 4 | 2 | — | — | — | — | — | — | — |
| 5 | 4 | 9 | 4 | 3 | 2 | — | — | — | — | — | — |
| 9 | 4 | 14 | 4 | 3 | 3 | 3 | 1 | — | — | — | — |
| 15 | 5 | 19 | 4 | 3 | 3 | 3 | 2 | 1 | 1 | 1 | — |
| 20 | 5 | 26 | 4 | 3 | 3 | 3 | 3 | 2 | 2 | 1 | 1 |""",
        "tips": "Mage Armor sustituye armadura. Detect Magic e Identify (ritual) ahorran tiempo. Protege tu libro.",
    },
}

LEVEL_LABELS = {
    0: "Trucos (nivel 0)",
    1: "Nivel 1",
    2: "Nivel 2",
    3: "Nivel 3",
    4: "Nivel 4",
    5: "Nivel 5",
    6: "Nivel 6",
    7: "Nivel 7",
    8: "Nivel 8",
    9: "Nivel 9",
}


def normalize_spell_key(name: str) -> str:
    """Normaliza comillas y mayúsculas para emparejar nombres de conjuro."""
    normalized = name.replace("\u2019", "'").replace("\u2018", "'").strip()
    return normalized.lower()


def load_hechizos_name_map() -> dict[str, str]:
    """Carga nombres en español desde hechizos/hechizos.md (inglés normalizado → español)."""
    name_map: dict[str, str] = {}
    for english, spanish in SPANISH_ONLY_NAMES.items():
        name_map[normalize_spell_key(english)] = spanish

    if not HECHIZOS_MD.exists():
        log.warning("No se encontró %s; solo se usarán nombres del mapa interno", HECHIZOS_MD)
        return name_map

    for line in HECHIZOS_MD.read_text(encoding="utf-8").splitlines():
        if not line.strip().startswith("- **"):
            continue
        match = re.search(r"\*\*([^*]+)\*\*", line)
        if not match:
            continue
        title = match.group(1).strip()
        pair = re.match(r"(.+?)\s*\(([^)]+)\)\s*$", title)
        if pair:
            spanish = pair.group(1).strip()
            english = pair.group(2).split(",")[0].strip()
            name_map[normalize_spell_key(english)] = spanish

    log.info(
        "Mapa de nombres cargado desde hechizos.md: %d entradas",
        len(name_map),
    )
    return name_map


def lookup_spanish_name(english: str, name_map: dict[str, str]) -> str | None:
    """Busca el nombre en español de un conjuro en el mapa de hechizos.md."""
    key = normalize_spell_key(english)
    if key in name_map:
        return name_map[key]
    alias = NAME_ALIASES.get(key)
    if alias:
        return name_map.get(normalize_spell_key(alias))
    return None


def format_spell_title(english: str, name_map: dict[str, str], cache: dict) -> str:
    """Formato 'Nombre (English)' como en hechizos.md."""
    spanish = lookup_spanish_name(english, name_map)
    if spanish:
        return f"{spanish} ({english})"
    if HAS_TRANSLATOR:
        translated = translate_text(english, cache, f"{english}/nombre")
        if translated and normalize_spell_key(translated) != normalize_spell_key(english):
            return f"{translated} ({english})"
    return english


def translate_range(value: str, cache: dict, contexto: str = "") -> str:
    if not value or value == "—":
        return value
    if " Component:" in value:
        value = value.split(" Component:")[0].strip()
    if value in RANGE_ES:
        return RANGE_ES[value]
    feet = re.match(r"^(\d+)\s*feet$", value, re.IGNORECASE)
    if feet:
        return f"{feet.group(1)} pies"
    miles = re.match(r"^(\d+)\s*miles?$", value, re.IGNORECASE)
    if miles:
        n = int(miles.group(1))
        return f"{n} millas" if n != 1 else "1 milla"
    return translate_text(value, cache, f"{contexto}/alcance")


def translate_components(value: str, cache: dict, contexto: str = "") -> str:
    if not value or value == "—":
        return value
    if "(" not in value:
        return value
    open_paren = value.index("(")
    prefix = value[:open_paren].strip()
    material = value[open_paren + 1 : value.rindex(")")].strip()
    material_es = translate_text(material, cache, f"{contexto}/componentes")
    return f"{prefix} ({material_es})"

def load_cache() -> dict:
    if CACHE_PATH.exists():
        cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        log.info("Caché de traducción cargada: %d entradas desde %s", len(cache), CACHE_PATH)
        return cache
    log.info("No existe caché de traducción; se creará en %s", CACHE_PATH)
    return {}


def save_cache(cache: dict) -> None:
    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("Caché de traducción guardada: %d entradas en %s", len(cache), CACHE_PATH)


def translate_text(text: str, cache: dict, contexto: str = "") -> str:
    if not text or not text.strip():
        return text
    key = text.strip()
    prefijo = f"[{contexto}] " if contexto else ""
    if key in cache:
        log.debug("%sTraducción desde caché (%d caracteres)", prefijo, len(key))
        return cache[key]
    if not HAS_TRANSLATOR:
        log.warning(
            "%sSin traductor disponible; se conserva el texto original en inglés",
            prefijo,
        )
        return text
    chunks = []
    remaining = key
    while remaining:
        chunk = remaining[:4500]
        if len(remaining) > 4500:
            split = chunk.rfind(". ")
            if split > 2000:
                chunk = remaining[: split + 1]
        chunks.append(chunk)
        remaining = remaining[len(chunk) :].lstrip()
    if len(chunks) > 1:
        log.debug("%sTexto dividido en %d fragmentos para traducir", prefijo, len(chunks))
    translated = []
    for i, chunk in enumerate(chunks, start=1):
        try:
            log.info(
                "%sTraduciendo fragmento %d/%d (%d caracteres)...",
                prefijo,
                i,
                len(chunks),
                len(chunk),
            )
            inicio = time.perf_counter()
            resultado = TRANSLATOR.translate(chunk)
            elapsed = time.perf_counter() - inicio
            translated.append(resultado)
            log.debug(
                "%sFragmento %d/%d traducido en %.2f s",
                prefijo,
                i,
                len(chunks),
                elapsed,
            )
            time.sleep(0.05)
        except Exception as exc:
            log.error(
                "%sError al traducir fragmento %d/%d: %s. Se usa texto original.",
                prefijo,
                i,
                len(chunks),
                exc,
            )
            return text
    result = " ".join(translated)
    cache[key] = result
    log.info("%sTraducción completada y añadida a la caché", prefijo)
    return result


def translate_casting_time(value: str) -> str:
    if " or Ritual" in value:
        base = value.replace(" or Ritual", "")
        return translate_casting_time(base) + " o Ritual"
    if " or " in value:
        parts = [translate_casting_time(p.strip()) for p in value.split(" or ")]
        return " o ".join(parts)
    return CASTING_TIME_ES.get(value, value)


def translate_duration(value: str) -> str:
    if value.startswith("Concentration"):
        rest = value.replace("Concentration, up to ", "").replace("Concentration, ", "")
        if rest.startswith("up to "):
            rest = rest[6:]
        tr = translate_duration(rest) if rest != value else rest
        return f"Concentración, hasta {tr}" if tr else "Concentración"
    for en, es in DURATION_ES.items():
        if value == en:
            return es
    if value.startswith("Instantaneous"):
        return "Instantáneo"
    return value.replace("hours", "horas").replace("hour", "hora").replace("minutes", "minutos").replace("minute", "minuto")


def parse_spells(text: str) -> dict:
    log.info("Analizando descripciones de conjuros del SRD...")
    spells = {}
    omitidos = 0
    parts = re.split(r"\n### ", text)
    log.debug("Se encontraron %d bloques de conjuro en el SRD", len(parts) - 1)
    for part in parts[1:]:
        lines = part.strip().split("\n")
        name = lines[0].strip()
        meta = ""
        meta_idx = 1
        for i, line in enumerate(lines[1:8], start=1):
            line = line.strip()
            if line.startswith("Level ") or " Cantrip (" in line:
                meta = line
                meta_idx = i
                break
        if not meta:
            omitidos += 1
            log.debug("Bloque omitido (sin metadatos de nivel): %s", name[:60])
            continue

        m = re.match(
            r"(?:Level (\d+) (\w+) \(([^)]+)\)|(\w+) Cantrip \(([^)]+)\))",
            meta,
        )
        if not m:
            omitidos += 1
            log.warning("No se pudo interpretar metadatos de '%s': %s", name, meta)
            continue
        if m.group(1):
            level = int(m.group(1))
            school = m.group(2)
            classes = [c.strip() for c in m.group(3).split(",")]
        else:
            level = 0
            school = m.group(4)
            classes = [c.strip() for c in m.group(5).split(",")]

        stats = {}
        idx = meta_idx + 1
        while idx < len(lines):
            stripped = lines[idx].strip()
            if not stripped:
                idx += 1
                continue
            if stripped.startswith("- Duration:"):
                stats["duration"] = stripped.replace("- Duration:", "").strip()
                idx += 1
                continue
            if stripped.startswith("- Components:"):
                stats["components"] = stripped.replace("- Components:", "").strip()
                idx += 1
                continue
            if stripped.startswith("- Range:"):
                raw_range = stripped.replace("- Range:", "").strip()
                if " Component:" in raw_range:
                    raw_range = raw_range.split(" Component:")[0].strip()
                stats["range"] = raw_range
                idx += 1
                continue
            if stripped.startswith("- Casting Time:"):
                stats["casting_time"] = stripped.replace("- Casting Time:", "").strip()
                idx += 1
                continue
            break

        body_lines = []
        for line in lines[idx:]:
            if line.startswith("## ") or line.startswith("### "):
                break
            if line.startswith("#### "):
                break
            body_lines.append(line)
        body = "\n".join(body_lines).strip()

        higher = ""
        cantrip_up = ""
        main_parts = []
        current = []
        for para in re.split(r"\n\n+", body):
            if para.startswith("Using a Higher-Level Spell Slot."):
                higher = para.replace("Using a Higher-Level Spell Slot.", "").strip()
            elif para.startswith("Cantrip Upgrade."):
                cantrip_up = para.replace("Cantrip Upgrade.", "").strip()
            else:
                main_parts.append(para)
        description = "\n\n".join(main_parts).strip()

        spells[name] = {
            "name": name,
            "level": level,
            "school": school,
            "classes": classes,
            "duration": stats.get("duration", "—"),
            "components": stats.get("components", "—"),
            "range": stats.get("range", "—"),
            "casting_time": stats.get("casting_time", "—"),
            "description": description,
            "higher_slot": higher,
            "cantrip_upgrade": cantrip_up,
            "ritual": "Ritual" in stats.get("casting_time", "") or "Ritual" in meta,
            "concentration": "Concentration" in stats.get("duration", ""),
        }
        log.debug(
            "Conjuro parseado: %s (nivel %s, %s, clases: %s)",
            name,
            level if level else "truco",
            school,
            ", ".join(classes),
        )
    log.info(
        "Análisis completado: %d conjuros válidos, %d bloques omitidos",
        len(spells),
        omitidos,
    )
    return spells


def format_spell_block(spell: dict, cache: dict, name_map: dict[str, str]) -> list:
    nombre = spell["name"]
    titulo = format_spell_title(nombre, name_map, cache)
    school = SCHOOL_ES.get(spell["school"], spell["school"])
    level_label = "Truco" if spell["level"] == 0 else f"Nivel {spell['level']}"
    ct = translate_casting_time(spell["casting_time"])
    dur = translate_duration(spell["duration"])
    rng = translate_range(spell["range"], cache, nombre)
    comps = translate_components(spell["components"], cache, nombre)
    tags = []
    if spell["ritual"]:
        tags.append("Ritual")
    if spell["concentration"]:
        tags.append("Concentración")
    tag_str = f" · *{', '.join(tags)}*" if tags else ""

    log.debug("Generando ficha de conjuro: %s", titulo)
    desc_es = translate_text(spell["description"], cache, f"{nombre}/efecto")
    higher_es = (
        translate_text(spell["higher_slot"], cache, f"{nombre}/espacio-superior")
        if spell["higher_slot"]
        else ""
    )
    cantrip_es = (
        translate_text(spell["cantrip_upgrade"], cache, f"{nombre}/mejora-truco")
        if spell["cantrip_upgrade"]
        else ""
    )

    lines = [
        f"#### {titulo}",
        "",
        f"**{level_label} · {school}**{tag_str}",
        "",
        f"| Tiempo | Alcance | Componentes | Duración |",
        f"| --- | --- | --- | --- |",
        f"| {ct} | {rng} | {comps} | {dur} |",
        "",
        "**Efecto:**",
        "",
        desc_es,
        "",
    ]
    if cantrip_es:
        lines.extend(["**Mejora del truco:**", "", cantrip_es, ""])
    if higher_es:
        lines.extend(["**Espacio de nivel superior:**", "", higher_es, ""])
    lines.append("---")
    lines.append("")
    return lines


def build_class_file(class_key: str, all_spells: dict, cache: dict, name_map: dict[str, str]) -> str:
    meta = CLASS_META[class_key]
    titulo = meta["title"]
    log.info("Generando guía de conjuros para %s (%s)...", titulo, class_key)
    class_spells = []
    for name, spell in all_spells.items():
        if class_key in spell["classes"]:
            class_spells.append(spell)
    class_spells.sort(key=lambda s: (s["level"], s["name"]))
    total = len(class_spells)
    log.info("  %s: %d conjuros en la lista de clase", titulo, total)

    lines = [
        f"# {meta['title']}",
        "",
        "## Resumen Breve",
        "",
        meta["summary"],
        "",
        f"Esta guía describe los **{total} conjuros** de la lista de {meta['title'].lower()} del Manual del Jugador 2024, con reglas y efectos según el SRD 2024. Para rasgos de clase, consulta la [guía de {meta['title'].lower()}]({meta['link_class']}).",
        "",
        "## Cómo Funciona La Magia",
        "",
        meta["casting"],
        "",
        "## Qué Anotar En La Hoja",
        "",
        meta["sheet"],
        "",
        "## Progresión De Conjuros",
        "",
        meta["slots_table"],
        "",
        "## Decisiones Al Crear Personaje (Nivel 1)",
        "",
        meta["decisions"],
        "",
        "## Conjuros Por Nivel",
        "",
        "Cada entrada incluye tiempo de lanzamiento, alcance, componentes, duración y **efecto traducido al español** a partir del SRD 2024. Los nombres siguen la nomenclatura de [hechizos.md](hechizos.md) (español con nombre original entre paréntesis).",
        "",
    ]

    by_level = {}
    for spell in class_spells:
        by_level.setdefault(spell["level"], []).append(spell)

    for lvl in sorted(by_level.keys()):
        spells = by_level[lvl]
        log.info(
            "  %s — %s: procesando %d conjuros",
            titulo,
            LEVEL_LABELS[lvl],
            len(spells),
        )
        lines.append(f"### {LEVEL_LABELS[lvl]} ({len(spells)} conjuros)")
        lines.append("")
        for spell in spells:
            lines.extend(format_spell_block(spell, cache, name_map))

    lines.extend(
        [
            "## Consejos De Selección",
            "",
            meta["tips"],
            "",
            "## Checklist Final",
            "",
            "- [ ] Anote característica de lanzamiento, CD y bonificador de ataque con conjuro.",
            "- [ ] Anote trucos, preparados y espacios según tu nivel.",
            "- [ ] Marque rituales y concentración en los hechizos elegidos.",
            "- [ ] Revise efectos completos aquí antes de preparar cada conjuro.",
            "- [ ] Confirme con el DM hechizos extra de especie o trasfondo.",
            "",
            "## Referencia Oficial",
            "",
            "Player's Handbook 2024 y [5e24srd.com — Spell Descriptions](https://5e24srd.com/spells/spell-descriptions.html).",
            "",
        ]
    )
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Genera guías de hechizos D&D 2024 desde el SRD con traducción al español.",
    )
    parser.add_argument(
        "--nivel-log",
        choices=["debug", "info", "aviso", "error"],
        default="info",
        help="Nivel de detalle del registro (predeterminado: info)",
    )
    parser.add_argument(
        "--silencioso",
        action="store_true",
        help="Solo muestra avisos y errores (equivalente a --nivel-log aviso)",
    )
    args = parser.parse_args()
    nivel = "aviso" if args.silencioso else args.nivel_log
    configurar_logging(nivel)

    log.info("=== Generador de guías de hechizos D&D 2024 ===")
    log.info("Archivo SRD: %s", SRD_PATH)
    log.info("Directorio de salida: %s", OUT_DIR)
    log.info(
        "Traductor deep_translator: %s",
        "disponible" if HAS_TRANSLATOR else "NO instalado",
    )

    if not SRD_PATH.exists():
        log.error("No se encontró el archivo SRD: %s", SRD_PATH)
        sys.exit(1)

    inicio_total = time.perf_counter()
    log.info("Leyendo archivo SRD (%d bytes)...", SRD_PATH.stat().st_size)
    text = SRD_PATH.read_text(encoding="utf-8")
    all_spells = parse_spells(text)
    cache = load_cache()
    name_map = load_hechizos_name_map()
    entradas_cache_inicial = len(cache)

    OUT_DIR.mkdir(exist_ok=True)
    log.info("Generando %d archivos de clase...", len(CLASS_META))
    for key in CLASS_META:
        inicio_clase = time.perf_counter()
        content = build_class_file(key, all_spells, cache, name_map)
        path = OUT_DIR / CLASS_META[key]["file"]
        path.write_text(content, encoding="utf-8")
        lineas = len(content.splitlines())
        log.info(
            "Archivo escrito: %s (%d líneas, %.1f s)",
            path,
            lineas,
            time.perf_counter() - inicio_clase,
        )

    save_cache(cache)
    nuevas_traducciones = len(cache) - entradas_cache_inicial
    elapsed = time.perf_counter() - inicio_total
    log.info("=== Proceso completado en %.1f s ===", elapsed)
    log.info("Conjuros únicos en SRD: %d", len(all_spells))
    log.info("Entradas en caché: %d (+%d nuevas)", len(cache), nuevas_traducciones)
    log.info("Archivos generados en: %s", OUT_DIR)


if __name__ == "__main__":
    main()
