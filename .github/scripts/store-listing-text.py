"""Update the search terms on an app's Microsoft Store page, or add a language.

Usage: python store-listing-text.py check|publish path/to/listing-text.json

The file holds:
  searchTerms  {language: [up to seven terms]}, which replace that language's terms
  newListings  {language: {shortDescription, description, features, releaseNotes,
               searchTerms, screenshots: [{file, caption}]}}, optional; a language
               the Store page already has is left as it is

`check` changes nothing: it tests the file and shows what would change. `publish`
makes a new submission from the published one, changes only these texts, reads
it back, and sends it to certification.

Uses the Microsoft Store submission API with the TENANT_ID, CLIENT_ID,
CLIENT_SECRET and PRODUCT_ID environment variables. Standard library only.
"""

import copy
import io
import json
import os
import re
import struct
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

API = "https://manage.devcenter.microsoft.com/v1.0/my/applications/"
# Other products' names and pricing words, which Store policy 10.1.3 forbids.
FORBIDDEN = re.compile(r"\b(word|excel|powerpoint|office|kindle|free)\b", re.I)


def request(method, url, body=None, headers=None):
    data = body if body is None or isinstance(body, bytes) else json.dumps(body).encode()
    call = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    if data is None and method in ("POST", "PUT"):
        call.add_header("Content-Length", "0")
    try:
        with urllib.request.urlopen(call, timeout=180) as answer:
            text = answer.read()
    except urllib.error.HTTPError as error:
        # The address can hold an upload key, so it is not printed.
        raise SystemExit(f"{method} failed: {error.code} {error.read().decode(errors='replace')[:800]}")
    return json.loads(text) if text.strip().startswith(b"{") else None


def sign_in():
    secret = "".join(c for c in os.environ["CLIENT_SECRET"] if "!" <= c <= "~")
    form = urllib.parse.urlencode({
        "grant_type": "client_credentials",
        "client_id": os.environ["CLIENT_ID"],
        "client_secret": secret,
        "resource": "https://manage.devcenter.microsoft.com",
    }).encode()
    answer = request("POST", f"https://login.microsoftonline.com/{os.environ['TENANT_ID']}/oauth2/token", form)
    return {"Authorization": "Bearer " + answer["access_token"], "Content-Type": "application/json"}


def field(record, name):
    """The API has written both fileName and FileName; find either."""
    for key in record:
        if key.lower() == name.lower():
            return key
    return name[0].upper() + name[1:]


def get(record, name):
    return record.get(field(record, name))


def listing_key(listings, language):
    return next((key for key in listings if key.lower() == language.lower()), None)


def base_of(listings, language):
    return get(listings[listing_key(listings, language)], "baseListing")


def check_terms(language, terms):
    words = sum(len(term.split()) for term in terms)
    problems = []
    if not 1 <= len(terms) <= 7:
        problems.append(f"{len(terms)} terms, the Store takes 1 to 7")
    if len({term.lower() for term in terms}) != len(terms):
        problems.append("a term is there twice")
    if words > 21:
        problems.append(f"{words} words, the Store takes 21")
    problems += [f"'{term}' is longer than 40 characters" for term in terms if len(term) > 40]
    problems += [f"'{term}' has a word the Store forbids" for term in terms if FORBIDDEN.search(term)]
    if problems:
        raise SystemExit(f"Search terms for {language}: " + "; ".join(problems))


def read_plan(path):
    plan = json.loads(path.read_text(encoding="utf-8"))
    terms, new = plan.get("searchTerms", {}), plan.get("newListings", {})
    for language, words in terms.items():
        check_terms(language, words)
    for language, text in new.items():
        check_terms(language, text["searchTerms"])
        limits = (("shortDescription", 1000), ("description", 10000), ("releaseNotes", 1500))
        for name, limit in limits:
            if not 0 < len(text[name]) <= limit:
                raise SystemExit(f"{language} {name} must have 1 to {limit} characters.")
        if len(text["features"]) > 20 or any(len(item) > 200 for item in text["features"]):
            raise SystemExit(f"{language} features: at most 20, each up to 200 characters.")
        for shot in text["screenshots"]:
            head = (path.parent / shot["file"]).read_bytes()[:24]
            if head[:8] != b"\x89PNG\r\n\x1a\n" or struct.unpack(">II", head[16:24]) != (1920, 1080):
                raise SystemExit(f"{shot['file']} must be a PNG of 1920x1080.")
            if not 0 < len(shot["caption"]) <= 200:
                raise SystemExit(f"The {language} caption of {shot['file']} must have 1 to 200 characters.")
    return terms, new


def apply(submission, terms, new, folder, pack):
    """Put the texts into the submission; say what changed."""
    listings = get(submission, "listings")
    changes = []
    for language, text in new.items():
        if listing_key(listings, language):
            print(f"{language}: the Store page already has this language, left as it is")
            continue
        # The English listing supplies the title, links and copyright line.
        listing = {"baseListing": copy.deepcopy(base_of(listings, "en-us")), "platformOverrides": {}}
        base = listing["baseListing"]
        for name in ("shortDescription", "description", "features", "releaseNotes"):
            base[field(base, name)] = text[name]
        base[field(base, "keywords")] = text["searchTerms"]
        images = []
        for shot in text["screenshots"]:
            name = f"{language}/{Path(shot['file']).name}"
            pack.write(folder / shot["file"], name)
            images.append({"FileName": name, "FileStatus": "PendingUpload",
                           "Description": shot["caption"], "ImageType": "Screenshot"})
        base[field(base, "images")] = images
        listings[language] = listing
        changes.append(language)
        print(f"{language}: new listing, {len(images)} screenshots, terms {text['searchTerms']}")
    for language, words in terms.items():
        if not listing_key(listings, language):
            raise SystemExit(f"The Store page has no {language} listing. It has {', '.join(listings)}.")
        base = base_of(listings, language)
        old = get(base, "keywords") or []
        if old == words:
            print(f"{language}: search terms already as wanted")
            continue
        base[field(base, "keywords")] = words
        changes.append(language)
        print(f"{language}: search terms {old} -> {words}")
    return changes


def confirm(saved, terms, new):
    """The Store must have kept what was sent."""
    listings = get(saved, "listings")
    wanted = {**{language: text["searchTerms"] for language, text in new.items()}, **terms}
    for language, words in wanted.items():
        if not listing_key(listings, language) or sorted(get(base_of(listings, language), "keywords") or []) != sorted(words):
            raise SystemExit(f"The Store did not keep the {language} text.")


def main(mode, path):
    terms, new = read_plan(path)
    headers = sign_in()
    app = API + os.environ["PRODUCT_ID"]
    state = request("GET", app, headers=headers)
    pending = get(state, "pendingApplicationSubmission")
    published = get(state, "lastPublishedApplicationSubmission")
    if not published:
        raise SystemExit("The app has no published submission to start from.")
    current = request("GET", f"{app}/submissions/{get(published, 'id')}", headers=headers)
    print("Languages on the Store page:", ", ".join(get(current, "listings")))
    with zipfile.ZipFile(io.BytesIO(), "w") as scratch:
        changes = apply(current, terms, new, path.parent, scratch)
    print("Waiting submission:", "yes" if pending else "none")
    if mode != "publish" or not changes:
        print("Nothing was sent.")
        return
    if pending:
        raise SystemExit("Another submission is waiting in Partner Center. Finish or delete it first.")

    submission = request("POST", f"{app}/submissions", headers=headers)
    number = get(submission, "id")
    print("New submission", number)
    try:
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as pack:
            apply(submission, terms, new, path.parent, pack)
            uploads = pack.namelist()
        if uploads:
            request("PUT", get(submission, "fileUploadUrl").replace("+", "%2B"), archive.getvalue(),
                    {"x-ms-blob-type": "BlockBlob", "Content-Type": "application/zip"})
        request("PUT", f"{app}/submissions/{number}", submission, headers)
        confirm(request("GET", f"{app}/submissions/{number}", headers=headers), terms, new)
    except BaseException:
        # Leave no half-made submission in Partner Center.
        request("DELETE", f"{app}/submissions/{number}", headers=headers)
        print("Removed the unfinished submission.")
        raise
    request("POST", f"{app}/submissions/{number}/commit", headers=headers)
    status = {}
    for _ in range(60):
        time.sleep(15)
        status = request("GET", f"{app}/submissions/{number}/status", headers=headers)
        if get(status, "status") != "CommitStarted":
            break
    result = get(status, "status")
    print("Status:", result)
    details = get(status, "statusDetails") or {}
    for group in ("errors", "warnings"):
        for item in get(details, group) or []:
            print(group, item)
    if result == "CommitStarted" or "Failed" in str(result):
        raise SystemExit(f"The Store has not accepted the submission ({result}).")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("check", "publish"):
        raise SystemExit(__doc__)
    main(sys.argv[1], Path(sys.argv[2]))
