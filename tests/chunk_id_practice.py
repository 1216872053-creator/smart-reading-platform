pages = [[400, 80], [300]]
next_id = 1
chunks = []

for page in pages:
    for length in page:
        chunks.append({"id": next_id, "length": length})
        next_id += 1
        
        if length < 400:
            break

        

print(chunks)