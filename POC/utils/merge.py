def merge_listing_chunks(chunks: list) -> dict:
    """
    Merge chunked LLM outputs for listing pages.
    """
    links = set()
    next_page = ""

    for chunk in chunks:
        links.update(chunk.get("opportunityLinks", []))
        if not next_page and chunk.get("nextPageLink"):
            next_page = chunk["nextPageLink"]

    return {
        "opportunityLinks": list(links),
        "nextPageLink": next_page
    }
