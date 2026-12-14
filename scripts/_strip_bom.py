"""Strip UTF-8 BOM from requirements.txt."""
BOM = b"\xef\xbb\xbf"
path = "requirements.txt"
data = open(path, "rb").read()
if data.startswith(BOM):
    open(path, "wb").write(data[3:])
    print(f"Stripped BOM from {path}")
else:
    print(f"No BOM in {path}")
