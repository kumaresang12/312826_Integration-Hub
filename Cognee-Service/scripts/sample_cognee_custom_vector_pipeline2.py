from cognee.infrastructure.databases.vector import get_vector_engine

async def run_vector_pipeline(file_path: str, collection: str = "my_collection"):
    await setup()

    # Load + chunk (same as before — your custom layer)
    loader = MyCustomLoader(file_path)
    raw_text = loader.load()
    chunker = MyCustomChunker(mimeType="text/plain", chunkSize=200, overlap=20)
    chunks = list(chunker.read(raw_text))

    # Get cognee's vector engine
    vector_engine = get_vector_engine()

    # Create collection if not exists
    await vector_engine.create_collection(
        collection_name=collection,
        payload_schema=None
    )

    # Embed and store each chunk directly — no graph, no entity extraction
    data_points = [
        {"id": str(uuid5(NAMESPACE_OID, chunk)), "text": chunk}
        for chunk in chunks
    ]

    await vector_engine.index_data_points(
        collection_name=collection,
        data_points=data_points
    )

    print(f"[vector pipeline] {len(chunks)} chunks embedded and stored.")