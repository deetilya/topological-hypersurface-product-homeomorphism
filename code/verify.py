"""Build or verify the private source package. Python 3.10+, pypdf and Tectonic."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import os
import platform
import re
import shutil
import subprocess
import tarfile
import tempfile
import zipfile
from fractions import Fraction as Q
from pathlib import Path

import pypdf

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"
SOURCE = "manuscript.tex"
STEM = "topological-hypersurface-product-homeomorphism-arxiv"
ARCHIVES = [ROOT / "arxiv" / (STEM + ext) for ext in (".tar.gz", ".zip")]
REPORT = ROOT / "code" / "verification_log.txt"
SUMS = ROOT / "SHA256SUMS"
EPOCH = 1798588800
FLAGS = ["--keep-logs", "-Z", "deterministic-mode", SOURCE]
AUTHOR = "Raditya Muhyidin Wijaya"
TITLE = "A product theorem for nearby nested hypersurfaces"
LOG_ISSUE = re.compile(
    r"^!|warning:|(?:over|under)full\s+\\[hv]box|undefined|missing character:"
    r"|multiply defined|rerun to get|fatal error|^error:", re.I | re.M)
LOCAL = re.compile(r"(?:[A-Za-z]:[\\/](?!/)|/(?:home|Users|tmp)/|file://|\\\\Users\\)")
OUTPUT = []


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def record(message):
    print(message)
    OUTPUT.append(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_source(data):
    text = data.decode("ascii")
    check(all(c in "\n\t" or " " <= c <= "~" for c in text), "Nonprinting source byte")
    check(not LOCAL.search(text), "Local path in source")
    check(not re.search(r"\\(?:include|input|bibliography|includegraphics)\b", text),
          "External source dependency")
    # This manuscript has literal keys, no generated labels, and no verbatim blocks.
    body = re.sub(r"(?<!\\)%[^\n]*", "", text)
    check(body.count(r"\begin{thebibliography}") == 1, "Expected one inline bibliography")
    for definition, consumer, name in [("bibitem", "cite", "bibliography"),
                                        ("label", "(?:eqref|ref|pageref)", "labels")]:
        keys = re.findall(r"\\" + definition + r"\{([^{}]+)\}", body)
        groups = re.findall(r"\\" + consumer + r"(?:\[[^\]]*\])?\{([^{}]+)\}", body)
        used = {key.strip() for group in groups for key in group.split(",")}
        check(keys and len(set(keys)) == len(keys), "Empty or duplicate " + name)
        check(set(keys) == used, f"Unmatched {name} keys {set(keys) ^ used}")
        record(f"PASS  {name} covered in both directions ({len(keys)} unique)")
    record(f"PASS  {len(data)} source bytes, 0 non-ASCII bytes, standalone source")
    return text


def check_log(data):
    log = data.decode("utf-8")
    match = LOG_ISSUE.search(log)
    check(match is None, f"TeX diagnostic {match}")
    check(not LOCAL.search(log), "Local path in log")
    match = re.search(r"Output written on manuscript\.(?:xdv|pdf) \((\d+) pages?", log)
    check(match, "Incomplete TeX log")
    return int(match[1])


def check_pdf(data, count, source):
    doc = pypdf.PdfReader(io.BytesIO(data), strict=True)
    check(len(doc.pages) == count, "Page count differs from TeX log")
    meta = doc.metadata
    check(meta.author == AUTHOR and meta.title == TITLE, "Unexpected PDF metadata")
    check(meta.creation_date.timestamp() == EPOCH, "Incorrect PDF creation time")
    pages = [p.extract_text() for p in doc.pages]
    check(all(p.strip() and "??" not in p for p in pages), "Empty page or unresolved reference")
    text = " ".join(" ".join(pages).split())
    for phrase in ("Independent Researcher", "0009-0000-7625-6596", "30 December 2026",
                   "OpenAI Codex", "Google Antigravity", "no Lean 4 formalization",
                   "human author takes full responsibility"):
        check(phrase in text, "Missing PDF text " + phrase)
    check(not LOCAL.search(text + str(meta)), "Local path in PDF")
    urls = set()
    for page in doc.pages:
        for ref in page.get("/Annots", []):
            action = ref.get_object().get("/A")
            if action:
                action = action.get_object()
                check(action.get("/S") in ("/GoTo", "/URI"), "Non-link PDF action")
                if "/URI" in action:
                    urls.add(str(action["/URI"]))
    expected = set(re.findall(r"\\href\{(https://[^{}]+)\}", source))
    check(urls == expected, f"External PDF link mismatch {urls ^ expected}")
    names = doc.trailer["/Root"].get("/Names")
    check(names is None or "/EmbeddedFiles" not in names.get_object(),
          "Unexpected embedded file")
    record(f"PASS  {count} PDF pages, metadata and disclosure, {len(urls)} external URLs")
    record("PASS  TeX log, no warnings, bad boxes, missing glyphs or unresolved references")


def check_heights():
    """Exact rational slopes, joins, strip bounds, order, and inverse identities."""
    cases = samples = 0
    for eps in (Q(1, 3), Q(1, 13), Q(1, 256), Q(1, 10**7)):
        for frac in (Q(1, 10**9), Q(1, 4), Q(1, 2), Q(99999, 100000)):
            mu = eps * frac
            left, right = (1 - eps) / mu, eps / (1 - mu)
            check(min(left, right) > 0 and left * mu == 1 - eps, "Stretch join")
            grid = sorted({a + (b-a) * Q(i, 64) for i in range(65)
                           for a, b in [(0, mu), (mu, eps), (eps, 1)]})
            previous = -1
            for u in grid:
                v = left*u if u <= mu else 1 - eps + right*(u - mu)
                inv = v / left if v <= 1 - eps else mu + (v - 1 + eps) / right
                check(previous < v <= 1 and inv == u, "Stretch order or inverse")
                if mu <= u < 1:
                    check(1 - eps <= v < 1, "Top strip")
                if u in (0, 1):
                    check(v == u, "Endpoint moved")
                previous = v
                samples += 1
            cases += 1
    record(f"PASS  exact rational height checks ({cases} profiles, {samples} samples)")


def check_tracks():
    """Evaluate the two actual homotopies on a square circle times an interval.

    The circle has perimeter 8. A horizontal point is encoded by arclength x
    modulo 8. The metric uses the two Cartesian coordinates and the height.
    For sup-norm radial projection to the square, omega(u) = 2u for u <= 1/2.
    Indeed the norm of the input differs from 1 by at most u. Equality occurs
    at (1, 1-2u) and (1-u, 1-u). Interval clamping cannot increase this bound.
    """
    tol = 2e-12

    def xyz(z):
        x, h = z
        x %= 8
        if x < 2:
            return (1., x-1, h)
        if x < 4:
            return (3-x, 1., h)
        if x < 6:
            return (-1., 5-x, h)
        return (x-7, -1., h)

    def retract(point):
        x, y, h = point
        norm = max(abs(x), abs(y))
        check(norm > 0, "Segment leaves neighborhood")
        x, y = x / norm, y / norm
        if x == 1:
            u = y + 1
        elif y == 1:
            u = 3 - x
        elif x == -1:
            u = 5 - y
        else:
            u = 7 + x
        return u % 8, min(1., max(0., h))

    def distance(z, w):
        return max(abs(a-b) for a, b in zip(xyz(z), xyz(w)))

    def segment(z, w):
        a, b = xyz(z), xyz(w)
        for i in range(17):
            yield retract(tuple(((16-i)*u + i*v)/16 for u, v in zip(a, b)))

    def diameter(track):
        return max(max(col) - min(col) for col in zip(*(xyz(z) for z in track)))

    def omega(u):
        check(0 <= u <= .5, "Modulus outside tested range")
        return 2*u

    count = 0
    for eps in (1/16, 1/64, 1/256, 1/1024):
        shift = .75*eps
        lam = omega(eps)
        bound_l, bound_m = 2*omega(4*lam), 2*(omega(2*lam) + 3*lam)

        def height(x):
            return 1 - eps + .25*eps**2 * (1 + xyz((x, 0))[0])

        def e(x):
            return (x + shift) % 8, height(x)

        def ceiling(x):
            return height(x - shift)

        def forward(z):
            x, h = z
            u = min(h / ceiling(x), 1.)
            return (x - shift*u*u) % 8, u

        def s(z):
            x, h = z
            return (x + shift*h) % 8, h*height(x)

        def r(z):
            return z if z[1] <= ceiling(z[0]) else e(forward(z)[0])

        worst_l = worst_m = 0.
        for j in range(64):
            x = j / 8
            check(distance(forward(e(x)), (x, 1.)) <= tol, "Inverse on top")
            check(distance(s((x, 1.)), e(x)) <= tol, "Top section")
            check(distance(e(x), (x, 1.)) <= eps + tol, "Embedding displacement")
            for i in range(17):
                z = (x, i/16)
                w = (x, ceiling(x)*i/16)
                for q in (z, w):
                    check(max(distance(q, forward(q)), distance(q, s(q))) <= lam+tol,
                          "Extension displacement")
                    check(distance(q, r(q)) <= 2*lam+tol, "Retraction displacement")
                check(distance(w, r(w)) <= tol, "Retraction on A")
                ab = forward(r(s(z)))
                sf = s(forward(w))
                check(distance(ab, z) <= 4*lam+tol and distance(sf, w) <= 2*lam+tol,
                      "Composite displacement")
                track_l = list(segment(ab, z))
                track_m = [r(v) for v in segment(sf, w)]
                check(all(0 <= h <= ceiling(u)+tol for u, h in track_m), "Track left A")
                check(max(distance(track_l[0], ab), distance(track_l[-1], z),
                          distance(track_m[0], r(sf)), distance(track_m[-1], w)) <= tol,
                      "Homotopy endpoints")
                dl, dm = diameter(track_l), diameter([forward(v) for v in track_m])
                check(dl <= bound_l+tol and dm <= bound_m+tol, "Track estimate")
                if i in (0, 16):
                    check(max(dl, diameter(track_m)) <= tol, "Boundary track moved")
                worst_l, worst_m = max(worst_l, dl), max(worst_m, dm)
                count += 1
        record(f"PASS  lambda={lam:.9g}  max diam L {worst_l:.8g} <= {bound_l:.8g}"
               f"  max diam aM {worst_m:.8g} <= {bound_m:.8g}")
    record(f"PASS  {count} pairs of sampled tracks, 17 times each, tolerance {tol:g}")
    record("Finite model checks are illustrative only. They do not verify the topology.")


def archive_bytes(path, source):
    stream = io.BytesIO()
    if path.suffix == ".zip":
        info = zipfile.ZipInfo(SOURCE, (2026, 12, 30, 0, 0, 0))
        info.create_system = 3
        info.external_attr = 0o100644 << 16
        info.compress_type = zipfile.ZIP_DEFLATED
        with zipfile.ZipFile(stream, "w") as archive:
            archive.writestr(info, source)
    else:
        info = tarfile.TarInfo(SOURCE)
        info.mtime = EPOCH
        info.mode = 0o644
        info.size = len(source)
        with gzip.GzipFile(fileobj=stream, mode="wb", filename="", mtime=EPOCH) as gz:
            with tarfile.open(fileobj=gz, mode="w", format=tarfile.USTAR_FORMAT) as tar:
                tar.addfile(info, io.BytesIO(source))
    return stream.getvalue()


def extract_one(path, data, target, source):
    """Accept one regular member only and choose the output pathname locally."""
    stream = io.BytesIO(data)
    if path.suffix == ".zip":
        with zipfile.ZipFile(stream) as z:
            check(z.namelist() == [SOURCE], "Unexpected ZIP members")
            info = z.getinfo(SOURCE)
            check(not info.is_dir() and info.file_size == len(source) and
                  (info.external_attr >> 16) & 0o170000 == 0o100000, "ZIP member type or size")
            result = z.read(SOURCE)
    else:
        with tarfile.open(fileobj=stream, mode="r:gz") as tar:
            check(tar.getnames() == [SOURCE], "Unexpected tar members")
            info = tar.getmember(SOURCE)
            check(info.isfile() and info.size == len(source), "Tar member type or size")
            result = tar.extractfile(info).read()
    check(result == source, "Archived source differs")
    (target / SOURCE).write_bytes(result)


def compile_one(directory, exe, env):
    check(list(directory.iterdir()) == [directory / SOURCE], "Build directory is not fresh")
    run = subprocess.run([exe, *FLAGS], cwd=directory, env=env, capture_output=True)
    output = (run.stdout + run.stderr).decode("utf-8", errors="replace")
    check(run.returncode == 0 and not LOG_ISSUE.search(output), output)
    log = (directory / "manuscript.log").read_bytes()
    pages = check_log(log)
    return (directory / "manuscript.pdf").read_bytes(), log, pages


def check_pdflatex(space, command, source, env):
    """Optional independent compatibility check. The reference PDF is from Tectonic."""
    exe = shutil.which(command)
    check(exe, "Supply --pdflatex with a path to pdfLaTeX")
    exe = Path(exe).resolve()
    target = space / "pdflatex"
    target.mkdir()
    (target / SOURCE).write_bytes(source)
    env = dict(env, TEXMFVAR=str(space / "var"), TEXMFCONFIG=str(space / "config"),
               TEXMFHOME=str(space / "home"), PATH=str(exe.parent) + os.pathsep + os.environ["PATH"])
    for _ in range(3):
        run = subprocess.run([str(exe), "-no-shell-escape", "-interaction=nonstopmode",
                              "-halt-on-error", SOURCE], cwd=target, env=env, capture_output=True)
        check(run.returncode == 0, run.stdout[-1000:].decode("utf-8", errors="replace"))
    log = (target / "manuscript.log").read_text(encoding="utf-8", errors="replace")
    check(not LOG_ISSUE.search(log), "pdfLaTeX diagnostic on final pass")
    header = log.splitlines()[0].split("(preloaded")[0].strip()
    check(not LOCAL.search(header), "Local path in pdfTeX version string")
    pdf = pypdf.PdfReader(target / "manuscript.pdf")
    check(pdf.metadata.title == TITLE and pdf.metadata.author == AUTHOR, "pdfLaTeX metadata")
    record(f"PASS  {header}, {len(pdf.pages)} pages, third pass clean")


def manifest():
    files = sorted((p for p in ROOT.rglob("*") if p.is_file() and p != SUMS),
                   key=lambda p: p.relative_to(ROOT).as_posix())
    return "".join(f"{digest(p.read_bytes())}  {p.relative_to(ROOT).as_posix()}\n"
                   for p in files).encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tectonic", default="tectonic", help="Tectonic executable or path")
    parser.add_argument("--pdflatex", help="Optional additional three-pass pdfLaTeX check")
    parser.add_argument("--build", action="store_true",
                        help="Regenerate the PDF, log, archives, report and manifest")
    args = parser.parse_args()
    exe = shutil.which(args.tectonic)
    check(exe, "Supply --tectonic with the path to Tectonic")
    exe = str(Path(exe).resolve())
    if not args.build:
        check(manifest() == SUMS.read_bytes(), "Initial manifest mismatch")
    version = subprocess.check_output([exe, "--version"], text=True).strip()
    record(f"Python {platform.python_version()} | pypdf {pypdf.__version__} | {version}")
    record(f"SOURCE_DATE_EPOCH={EPOCH}")
    record("tectonic " + " ".join(FLAGS))
    source = (PAPER / SOURCE).read_bytes()
    tex = check_source(source)
    check_heights()
    check_tracks()
    env = dict(os.environ, SOURCE_DATE_EPOCH=str(EPOCH))
    packages = {}
    with tempfile.TemporaryDirectory(prefix="hypersurface-") as temp:
        space = Path(temp)
        # The source uses only TeX-bundle fonts. Some Windows installations
        # lack a system Fontconfig file, so provide an empty local one there.
        if os.name == "nt" and not env.get("FONTCONFIG_FILE"):
            conf = space / "fonts.conf"
            conf.write_text('<?xml version="1.0"?>\n<fontconfig/>\n', encoding="ascii")
            env["FONTCONFIG_FILE"] = str(conf)
        clean = space / "canonical"
        clean.mkdir()
        (clean / SOURCE).write_bytes(source)
        pdf, log, pages = compile_one(clean, exe, env)
        check_pdf(pdf, pages, tex)
        if not args.build:
            check(pdf == (PAPER / "manuscript.pdf").read_bytes(), "Canonical PDF mismatch")
            check(check_log((PAPER / "manuscript.log").read_bytes()) == pages, "Stored log")
        record("SHA-256  manuscript.tex  " + digest(source))
        record("SHA-256  manuscript.pdf  " + digest(pdf))
        for i, archive in enumerate(ARCHIVES):
            data = archive_bytes(archive, source) if args.build else archive.read_bytes()
            packages[archive] = data
            directory = space / f"extract-{i}"
            directory.mkdir()
            extract_one(archive, data, directory, source)
            copy, _, length = compile_one(directory, exe, env)
            check(length == pages and copy == pdf, "PDF bytes differ for " + archive.name)
            record(f"PASS  {archive.name} has only {SOURCE} at root")
            record(f"PASS  fresh extraction and build, identical {len(copy)} PDF bytes")
            record("SHA-256  " + archive.name + "  " + digest(data))
        if args.pdflatex:
            check_pdflatex(space, args.pdflatex, source, env)
    if args.build:
        for path, data in packages.items():
            path.write_bytes(data)
        (PAPER / "manuscript.pdf").write_bytes(pdf)
        (PAPER / "manuscript.log").write_bytes(log)
        REPORT.write_bytes(("\n".join(OUTPUT) + "\n").encode("utf-8"))
        SUMS.write_bytes(manifest())
    check(manifest() == SUMS.read_bytes(), "Manifest mismatch")
    print("PASS  SHA256SUMS matches every file except the manifest itself")


if __name__ == "__main__":
    main()
