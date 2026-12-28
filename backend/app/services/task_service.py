
import re
import unicodedata

from datetime import date, datetime, time, timezone


MONTHS = {
    "janeiro": 1,
    "fevereiro": 2,
    "marco": 3,
    "abril": 4,
    "maio": 5,
    "junho": 6,
    "julho": 7,
    "agosto": 8,
    "setembro": 9,
    "outubro": 10,
    "novembro": 11,
    "dezembro": 12,
}


def normalize_text(value: str) -> str:
    """Normaliza textos para comparação e deduplicação."""

    normalized = unicodedata.normalize("NFKC", value)
    return " ".join(normalized.casefold().split())


def strip_accents(value: str) -> str:
    """Remove acentos (ex.: 'março' vira 'marco')."""

    decomposed = unicodedata.normalize("NFKD", value)
    return "".join(
        char for char in decomposed if not unicodedata.combining(char)
    )


def parse_due_date(value: str | None) -> datetime | None:
    """
    Converte datas explícitas para datetime.

    Datas ambíguas, períodos e datas sem ano permanecem sem
    due_date, mas o texto original será preservado na descrição.
    """

    if not value or not isinstance(value, str):
        return None

    raw = value.strip()

    # ISO com horário.
    try:
        if "T" in raw:
            parsed_datetime = datetime.fromisoformat(
                raw.replace("Z", "+00:00")
            )

            if parsed_datetime.tzinfo is None:
                parsed_datetime = parsed_datetime.replace(
                    tzinfo=timezone.utc
                )

            return parsed_datetime

    except ValueError:
        pass

    # ISO somente com data.
    try:
        parsed_date = date.fromisoformat(raw)

        return datetime.combine(
            parsed_date,
            time(12, 0),
            tzinfo=timezone.utc,
        )

    except ValueError:
        pass

    # Data no formato DD/MM/AAAA ou DD-MM-AAAA.
    for date_format in ("%d/%m/%Y", "%d-%m-%Y"):
        try:
            parsed_date = datetime.strptime(
                raw,
                date_format,
            ).date()

            return datetime.combine(
                parsed_date,
                time(12, 0),
                tzinfo=timezone.utc,
            )

        except ValueError:
            continue

    # Data por extenso: 10 de janeiro de 2027 (aceita "março" e "1º").
    # Os acentos são removidos antes, senão "março" nunca seria reconhecido.
    normalized = strip_accents(normalize_text(raw))

    match = re.fullmatch(
        r"(?:dia\s+|em\s+)?"
        r"(\d{1,2})[º°o]?\s+de\s+"
        r"([a-z]+)\s+de\s+"
        r"(\d{4})",
        normalized,
    )

    if match:
        day = int(match.group(1))
        month_name = match.group(2)
        year = int(match.group(3))

        month = MONTHS.get(month_name)

        if month:
            try:
                parsed_date = date(year, month, day)

                return datetime.combine(
                    parsed_date,
                    time(12, 0),
                    tzinfo=timezone.utc,
                )

            except ValueError:
                pass

    # Não tenta adivinhar datas relativas ou períodos.
    return None


def task_identity(
    title: str,
    due_date: datetime | None,
    source_page: int | None,
) -> tuple:
    """Gera uma chave para evitar tarefas duplicadas."""

    due_date_key = (
        due_date.date().isoformat()
        if due_date is not None
        else None
    )

    return (
        normalize_text(title),
        due_date_key,
        source_page,
    )


def valid_page(value) -> int | None:
    """Valida o número da página de origem."""

    if isinstance(value, int) and not isinstance(value, bool):
        return value if value > 0 else None

    return None


def build_task_candidates(
    extracted_data: dict,
) -> list[dict]:
    """
    Transforma os dados da análise do edital em candidatos
    a tarefas para o checklist.
    """

    candidates = []

    # 1. Documentos e requisitos.
    for item in extracted_data.get("required_documents", []):
        if not isinstance(item, dict):
            continue

        description = str(
            item.get("description") or ""
        ).strip()

        if not description:
            continue

        category = str(
            item.get("category") or ""
        ).strip()

        title = f"Verificar: {description}"

        if len(title) > 255:
            title = title[:252] + "..."

        task_description = description

        if category:
            task_description = (
                f"Categoria identificada: {category}\n\n"
                f"{description}"
            )

        candidates.append({
            "title": title,
            "description": task_description,
            "due_date": None,
            "source_page": valid_page(
                item.get("source_page")
            ),
        })

    # 2. Datas importantes.
    for item in extracted_data.get("important_dates", []):
        if not isinstance(item, dict):
            continue

        event = str(item.get("event") or "").strip()

        if not event:
            continue

        title = f"Acompanhar: {event}"

        if len(title) > 255:
            title = title[:252] + "..."

        original_date = item.get("date")
        details = item.get("details")

        description_parts = []

        if original_date:
            description_parts.append(
                f"Data indicada no edital: {original_date}"
            )

        if details:
            description_parts.append(str(details))

        if not description_parts:
            description_parts.append(
                "Consulte os detalhes desse evento no edital."
            )

        candidates.append({
            "title": title,
            "description": "\n\n".join(description_parts),
            "due_date": parse_due_date(original_date),
            "source_page": valid_page(
                item.get("source_page")
            ),
        })

    # 3. Etapas do edital.
    for item in extracted_data.get("stages", []):
        if not isinstance(item, dict):
            continue

        name = str(item.get("name") or "").strip()

        if not name:
            continue

        description = str(
            item.get("description") or ""
        ).strip()

        deadline = item.get("deadline")

        description_parts = [description] if description else []

        if deadline:
            description_parts.append(
                f"Prazo indicado no edital: {deadline}"
            )

        title = f"Acompanhar etapa: {name}"

        if len(title) > 255:
            title = title[:252] + "..."

        candidates.append({
            "title": title,
            "description": "\n\n".join(description_parts) or None,
            "due_date": parse_due_date(deadline),
            "source_page": valid_page(
                item.get("source_page")
            ),
        })

    # Remove duplicações dentro da própria análise.
    unique_candidates = []
    seen = set()

    for candidate in candidates:
        key = task_identity(
            candidate["title"],
            candidate["due_date"],
            candidate["source_page"],
        )

        if key in seen:
            continue

        seen.add(key)
        unique_candidates.append(candidate)

    return unique_candidates
