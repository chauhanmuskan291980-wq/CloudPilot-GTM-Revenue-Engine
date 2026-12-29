def validate_event(event:dict)->str | None:
    if not isinstance(event,dict):
        return "Event must be a JSON object"

    event_id = event.get("event_id")

    if not isinstance(event_id,str) or not event_id.strip():
        return "Missing or invalid event_id"

    event_type = event.get("event_type")

    if not isinstance(event_type,str) or not event_type.strip():
        return "Missing or invalid event_type"

    return None