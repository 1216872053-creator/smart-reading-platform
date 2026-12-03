expected_ids = [4]
keyword_ids = [4, 2, 6]
vector_ids = []
keyword_first_hit = False

if keyword_ids:
    keyword_first_hit = keyword_ids[0] in expected_ids

vector_first_hit = False

if vector_ids:
    vector_first_hit = vector_ids[0] in expected_ids

if keyword_first_hit:
    print("True")
else:
    print("False")
if vector_first_hit:
    print("True")
else:
    print("False")