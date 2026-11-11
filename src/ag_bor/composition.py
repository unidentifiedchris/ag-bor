from datetime import datetime, timezone


class ContentError(ValueError):
    pass


def compose(request):
    context = request.input.context_pack
    brief = request.input.brief
    facts = {fact.id: fact for fact in context.facts}
    selected = []
    for identifier in (brief.title_fact_id, brief.detail_fact_id):
        if identifier not in facts:
            raise ContentError(f"Hecho inexistente: {identifier}")
        fact = facts[identifier]
        if not fact.valid_from <= datetime.now(timezone.utc) < fact.valid_until:
            raise ContentError(f"Hecho fuera de vigencia: {identifier}")
        selected.append(fact)
    title, detail = [f.text for f in selected]
    if len(title) > 100:
        raise ContentError("El título excede 100 caracteres; requiere un hecho más breve")
    return {
        "brand": context.brand.model_dump(), "title": title, "detail": detail,
        "height": 1350 if brief.format == "4:5" else 1080,
        "title_size": 100 if len(title) <= 45 else 76,
        "template": brief.template,
    }, selected
