"""Download the ten public CEVAE IHDP replications at an immutable revision."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import urllib.request

ROOT = Path(__file__).resolve().parent
REVISION = "9081f863e24ce21bd34c8d6a41bf0edc7d1b65dd"
BASE = f"https://raw.githubusercontent.com/AMLab-Amsterdam/CEVAE/{REVISION}"


def main():
    data = ROOT / "data"
    data.mkdir(exist_ok=True)
    def get(i):
        name = f"ihdp_npci_{i}.csv"
        url = f"{BASE}/datasets/IHDP/csv/{name}"
        content = urllib.request.urlopen(url, timeout=60).read()
        (data / name).write_bytes(content)
        return {"file": name, "url": url, "sha256": hashlib.sha256(content).hexdigest(), "bytes": len(content)}
    with ThreadPoolExecutor(max_workers=4) as pool:
        files = list(pool.map(get, range(1, 11)))
    (data / "manifest.json").write_text(json.dumps({"revision": REVISION, "files": files}, indent=2) + "\n")
    (data / "upstream_datasets.py").write_bytes(urllib.request.urlopen(f"{BASE}/datasets.py", timeout=60).read())
    print(f"Downloaded {len(files)} replications at {REVISION}")


if __name__ == "__main__":
    main()
