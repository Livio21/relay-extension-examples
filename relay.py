#!/usr/bin/env python3
"""Makes, signs and checks a Relay extension list. Needs Python 3.9 and openssl.

  python3 relay.py setup OWNER/REPO    once: make your keys and repository.json
  python3 relay.py index v1.0.5        list the built APKs of release v1.0.5 and sign the list
  python3 relay.py check               check the list in this folder the way Relay does
  python3 relay.py check OWNER/REPO    the same for a published list, with its downloads
"""

import base64
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
KEYS = ROOT / "keys"
LIST_KEY = KEYS / "list-signing.pem"
APK_KEY = KEYS / "apk-signing.p12"
PASSWORD = KEYS / "password.txt"
SECRET = KEYS / "github-secret.txt"
DESCRIPTOR = ROOT / "repository.json"
INDEX = ROOT / "index.json"
SIGNATURE = ROOT / "index.json.sig"
EXAMPLE_ID = "org.example."


class Problem(Exception):
    pass


def need(condition, message):
    if not condition:
        raise Problem(message)


def openssl(*arguments, data=None):
    result = subprocess.run(["openssl", *map(str, arguments)], input=data, capture_output=True)
    need(result.returncode == 0, "openssl: " + result.stderr.decode(errors="replace").strip())
    return result.stdout


def write_json(path, value):
    path.write_bytes((json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode())


def sources():
    """Every source except the blank template, with its extension.json."""
    for file in sorted(ROOT.glob("sources/*/extension.json")):
        if file.parent.name != "template":
            yield file.parent, json.loads(file.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- setup

def setup(address):
    match = re.fullmatch(r"([A-Za-z0-9-]+)/([A-Za-z0-9._-]+)", address)
    need(match, "Write it as owner/repo, as on GitHub.")
    owner, name = match.groups()
    need(not KEYS.exists(), "keys/ is already there. Keep it: people who added your list trust those keys.")
    openssl("version")  # Stop before making anything if it is not installed.

    os.umask(0o077)
    KEYS.mkdir()
    password = secrets.token_hex(24)
    PASSWORD.write_text(password)
    openssl("ecparam", "-name", "prime256v1", "-genkey", "-noout", "-out", LIST_KEY)
    with tempfile.TemporaryDirectory() as folder:
        key, certificate = Path(folder, "key.pem"), Path(folder, "certificate.pem")
        openssl("req", "-x509", "-newkey", "rsa:3072", "-nodes", "-days", "10950", "-subj", f"/CN={owner}",
                "-keyout", key, "-out", certificate)
        openssl("pkcs12", "-export", "-name", "relay", "-inkey", key, "-in", certificate,
                "-passout", f"file:{PASSWORD}", "-out", APK_KEY)
    files = {path.name: base64.b64encode(path.read_bytes()).decode() for path in (LIST_KEY, APK_KEY, PASSWORD)}
    SECRET.write_text(base64.b64encode(json.dumps(files).encode()).decode())

    os.umask(0o022)
    repository_id = f"{owner}.{name}".lower()
    write_json(DESCRIPTOR, {
        "schemaVersion": 1,
        "repositoryId": repository_id,
        "name": f"{owner}'s Relay extensions",
        "indexUrl": f"https://raw.githubusercontent.com/{owner}/{name}/main/index.json",
        "signingAlgorithm": "ECDSA_P256_SHA256",
        "signingPublicKey": base64.b64encode(openssl("ec", "-in", LIST_KEY, "-pubout", "-outform", "DER")).decode(),
    })
    write_json(INDEX, {"schemaVersion": 1, "repositoryId": repository_id, "extensions": []})
    sign()

    # Android tells apps apart by this ID, so yours has to differ from everyone else's.
    prefix = "io.github." + re.sub(r"^(?=\d)", "x", owner.lower().replace("-", "_")) + "."
    for file in ROOT.glob("sources/*/extension.json"):
        text = file.read_text(encoding="utf-8")
        file.write_text(text.replace(f'"id": "{EXAMPLE_ID}', f'"id": "{prefix}'), encoding="utf-8")

    print(f"""Made your keys in keys/ and wrote repository.json.

1. Keep a copy of keys/ somewhere safe and private. If you lose it, everyone
   has to remove your list and its extensions and add them again.
2. On GitHub, open Settings > Secrets and variables > Actions, choose
   New repository secret, name it RELAY_KEYS, and paste all of
   keys/github-secret.txt as its value.""")


def unpack():
    """On GitHub: puts the RELAY_KEYS secret back into keys/."""
    value = os.environ.get("RELAY_KEYS", "").strip()
    need(value, "There is no RELAY_KEYS secret yet. Steps 4 and 5 of the README add it.")
    need(DESCRIPTOR.exists(), "There is no repository.json yet. Step 4 of the README makes it.")
    os.umask(0o077)
    KEYS.mkdir(exist_ok=True)
    try:
        files = json.loads(base64.b64decode(value, validate=True))
        for path in (LIST_KEY, APK_KEY, PASSWORD):
            path.write_bytes(base64.b64decode(files[path.name]))
    except (ValueError, KeyError, TypeError):
        raise Problem("RELAY_KEYS is not complete. Paste all of keys/github-secret.txt again.") from None


# ---------------------------------------------------------------- index

def sign():
    SIGNATURE.write_bytes(base64.b64encode(openssl("dgst", "-sha256", "-sign", LIST_KEY, INDEX)))


def index(tag):
    need(re.fullmatch(r"v\d+(\.\d+)*", tag), "Write the release as v1.0.5.")
    need(LIST_KEY.exists(), "There are no keys here. Run `python3 relay.py setup OWNER/REPO` first.")
    descriptor = json.loads(DESCRIPTOR.read_text(encoding="utf-8"))
    repository = descriptor["indexUrl"].split("/")[3:5]
    certificate = openssl("pkcs12", "-in", APK_KEY, "-passin", f"file:{PASSWORD}", "-nokeys", "-clcerts")
    fingerprint = hashlib.sha256(openssl("x509", "-outform", "DER", data=certificate)).hexdigest()

    release = ROOT / "build" / "release"
    release.mkdir(parents=True, exist_ok=True)
    for old in release.glob("*.apk"):
        old.unlink()
    extensions = []
    for folder, details in sources():
        need(not details["id"].startswith(EXAMPLE_ID), f"Give sources/{folder.name} an ID of your own in extension.json.")
        built = folder / "build/outputs/apk/release" / f"{folder.name}-release.apk"
        need(built.exists(), f"Build first: ./gradlew assembleRelease ({built.name} is missing or unsigned)")
        apk = built.read_bytes()
        (release / f"{folder.name}.apk").write_bytes(apk)
        extensions.append({
            "id": details["id"],
            "name": details["name"],
            "version": tag[1:],
            "kind": "SOURCE",
            "api": {"minimum": details["api"], "maximum": details["api"]},
            "artifactUrl": f"https://github.com/{'/'.join(repository)}/releases/download/{tag}/{folder.name}.apk",
            "sha256": hashlib.sha256(apk).hexdigest(),
            "artifactSizeBytes": len(apk),
            "permissions": ["NETWORK"],
            "androidPackageName": details["id"],
            "androidSigningCertificateSha256": fingerprint,
        })
    write_json(INDEX, {"schemaVersion": 1, "repositoryId": descriptor["repositoryId"], "extensions": extensions})
    sign()
    check()


# ---------------------------------------------------------------- check

def download(url, limit):
    with urllib.request.urlopen(url, timeout=60) as response:
        body = response.read(limit + 1)
    need(len(body) <= limit, f"{url} is too large.")
    return body


def check(address=None):
    """Repeats the checks Relay makes before it trusts a list or installs from it."""
    if address:
        raw = f"https://raw.githubusercontent.com/{address}/main/repository.json"
        descriptor = json.loads(download(raw, 32_768))
    else:
        need(DESCRIPTOR.exists(), "There is no repository.json yet. Run `python3 relay.py setup OWNER/REPO` first.")
        descriptor = json.loads(DESCRIPTOR.read_bytes())

    need(descriptor["schemaVersion"] == 1, "repository.json: schemaVersion must be 1.")
    need(re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,127}", descriptor["repositoryId"]), "repository.json: repositoryId is not valid.")
    need(0 < len(descriptor["name"].strip()) <= 128, "repository.json: name must be 1 to 128 characters.")
    need(re.fullmatch(r"https://[^?#\s]+", descriptor["indexUrl"]), "repository.json: indexUrl must be a plain https address.")
    need(descriptor["signingAlgorithm"] == "ECDSA_P256_SHA256", "repository.json: signingAlgorithm must be ECDSA_P256_SHA256.")
    public_key = base64.b64decode(descriptor["signingPublicKey"], validate=True)

    if address:
        body = download(descriptor["indexUrl"], 2_000_000)
        signature = download(descriptor["indexUrl"] + ".sig", 512)
    else:
        body, signature = INDEX.read_bytes(), SIGNATURE.read_bytes()
    with tempfile.TemporaryDirectory() as folder:
        key, sig = Path(folder, "key.der"), Path(folder, "sig")
        key.write_bytes(public_key)
        sig.write_bytes(base64.b64decode(signature.strip(), validate=True))
        try:
            openssl("dgst", "-sha256", "-verify", key, "-keyform", "DER", "-signature", sig, data=body)
        except Problem:
            raise Problem("The signature does not match index.json. Relay would refuse this list.") from None

    catalogue = json.loads(body)
    need(catalogue["schemaVersion"] == 1, "index.json: schemaVersion must be 1.")
    need(catalogue["repositoryId"] == descriptor["repositoryId"], "index.json and repository.json have different IDs.")
    entries = catalogue["extensions"]
    need(len(entries) <= 500, "index.json: a list can hold 500 extensions.")
    need(len({entry["id"] for entry in entries}) == len(entries), "index.json: two extensions have the same ID.")
    for entry in entries:
        name = entry["id"]
        need(re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,127}", name), f"{name}: the ID is not valid.")
        need(re.fullmatch(r"[A-Za-z]\w*(\.[A-Za-z]\w*)+", entry["androidPackageName"], re.ASCII),
             f"{name}: in the Android ID, every part between dots must start with a letter.")
        need(entry["kind"] == "SOURCE" and entry["permissions"] == ["NETWORK"], f"{name}: kind or permissions are not valid.")
        need(2 <= entry["api"]["minimum"] <= entry["api"]["maximum"] <= 4, f"{name}: Relay supports API 2 to 4.")
        need(re.fullmatch(r"https://[^?#\s]+", entry["artifactUrl"]), f"{name}: the download must be a plain https address.")
        need(re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]), f"{name}: sha256 is not valid.")
        need(re.fullmatch(r"[0-9a-f]{64}", entry["androidSigningCertificateSha256"]), f"{name}: the certificate is not valid.")
        need(0 < entry["artifactSizeBytes"] <= 100_000_000, f"{name}: the download must be under 100 MB.")
        if address:
            apk = download(entry["artifactUrl"], 100_000_000)
        else:
            file = ROOT / "build" / "release" / entry["artifactUrl"].rsplit("/", 1)[1]
            if not file.exists():
                continue
            apk = file.read_bytes()
        need(len(apk) == entry["artifactSizeBytes"] and hashlib.sha256(apk).hexdigest() == entry["sha256"],
             f"{name}: the download is not the file that was listed.")

    print(f"The list is signed correctly and holds {len(entries)} extension(s).")
    fingerprint = hashlib.sha256(public_key).hexdigest()[:16]
    print("Key, as Relay shows it:", " ".join(re.findall("....", fingerprint)))


def main(arguments):
    commands = {"setup": (setup, 1, 1), "unpack": (unpack, 0, 0), "index": (index, 1, 1), "check": (check, 0, 1)}
    function, least, most = commands.get(arguments[0] if arguments else "", (None, 0, 0))
    if function is None or not least <= len(arguments) - 1 <= most:
        sys.exit(__doc__)
    try:
        function(*arguments[1:])
    except Problem as problem:
        sys.exit(str(problem))
    except FileNotFoundError as missing:
        sys.exit(f"Could not find {missing.filename}.")


if __name__ == "__main__":
    main(sys.argv[1:])
