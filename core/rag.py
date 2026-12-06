def search_kb(question, docs, model, collection, top=3):
    instruction = "为这个句子生成表示以用于检索相关文章："
    question_vector = model.encode(instruction + question) #编码并保存为问题向量  
    result = collection.query(
        query_embeddings=[question_vector.tolist()],
        n_results = top,
    )
    docs_by_id = {}
    for doc in docs:
        docs_by_id[str(doc["id"])] = doc

    hits = []
    for doc_id in result["ids"][0]:
        if doc_id in docs_by_id:
            hits.append(docs_by_id[doc_id])

    return hits