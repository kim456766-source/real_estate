"""Collect the website's translatable text and build the translation files (no GNU gettext needed).

    python manage.py translations                 # update locale/<lang>/LC_MESSAGES/django.po and compile .mo
    python manage.py translations --fill FILE     # also apply translations from a JSON file:
                                                  #   {"English text": {"fr": "...", "rw": "...", "sw": "..."}}
    python manage.py translations --missing       # list what still needs translating

Text is found in templates ({% translate %}, {% blocktranslate %}) and Python (_(), gettext...()).
The .po files are the source of truth: translators can edit them (e.g. with Poedit), then run this again.
Needs `polib` (requirements-dev.txt) on the computer that builds; the server only reads the .mo files.
"""
import ast
import json
import re
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils.translation.template import templatize

PLURALS = {"fr": "nplurals=2; plural=(n > 1);", "rw": "nplurals=2; plural=(n != 1);",
           "sw": "nplurals=2; plural=(n != 1);"}
PY_FUNCS = {"_": "s", "gettext": "s", "gettext_lazy": "s", "gettext_noop": "s", "ngettext": "p", "ngettext_lazy": "p",
            "pgettext": "c", "pgettext_lazy": "c"}
APPS = ["accounts", "appointments", "blog", "core", "dashboard", "favorites", "inquiries", "notifications",
        "pages", "payments", "properties", "config"]
STRING = r"""u?(?:'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")"""  # templatize writes u'...'
CALL = re.compile(r"\b(gettext|ngettext|pgettext|npgettext)\(\s*(" + STRING + r")(?:\s*,\s*(" + STRING + r"))?")


def from_templates(base):
    found = {}
    for path in sorted(Path(base).rglob("*.html")) + sorted(Path(base).rglob("*.txt")):
        text = path.read_text(encoding="utf-8")
        if not re.search(r"{%\s*load\s[^%]*i18n", text):
            continue
        for m in CALL.finditer(templatize(text, origin=str(path))):
            func, a, b = m.group(1), ast.literal_eval(m.group(2)), m.group(3) and ast.literal_eval(m.group(3))
            if func == "pgettext":
                key = (a, b, None)            # (context, msgid)
            elif func == "ngettext":
                key = (None, a, b)            # (msgid, plural)
            else:
                key = (None, a, None)
            found.setdefault(key, set()).add(f"{path.relative_to(settings.BASE_DIR)}")
    return found


def from_python():
    found = {}
    for app in APPS:
        for path in sorted((Path(settings.BASE_DIR) / app).rglob("*.py")):
            if "migrations" in path.parts:
                continue
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"))
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in PY_FUNCS):
                    continue
                args = [a.value if isinstance(a, ast.Constant) and isinstance(a.value, str) else None for a in node.args]
                kind = PY_FUNCS[node.func.id]
                if kind == "s" and args and args[0]:
                    key = (None, args[0], None)
                elif kind == "p" and len(args) >= 2 and args[0] and args[1]:
                    key = (None, args[0], args[1])
                elif kind == "c" and len(args) >= 2 and args[0] and args[1]:
                    key = (args[0], args[1], None)
                else:
                    continue
                found.setdefault(key, set()).add(str(path.relative_to(settings.BASE_DIR)))
    return found


class Command(BaseCommand):
    help = "Update and compile the website translations (French, Kinyarwanda, Swahili)"

    def add_arguments(self, parser):
        parser.add_argument("--fill", help="JSON file with translations to apply")
        parser.add_argument("--missing", action="store_true", help="list untranslated text")

    def handle(self, *args, **opts):
        import polib

        found = from_templates(Path(settings.BASE_DIR) / "templates")
        for key, where in from_python().items():
            found.setdefault(key, set()).update(where)
        fill = json.loads(Path(opts["fill"]).read_text(encoding="utf-8")) if opts.get("fill") else {}
        langs = [code for code, _ in settings.LANGUAGES if code != settings.LANGUAGE_CODE]
        for lang in langs:
            folder = Path(settings.LOCALE_PATHS[0]) / lang / "LC_MESSAGES"
            folder.mkdir(parents=True, exist_ok=True)
            po_path = folder / "django.po"
            po = polib.pofile(str(po_path)) if po_path.exists() else polib.POFile()
            po.metadata = {"Project-Id-Version": "Theo Property", "Language": lang, "MIME-Version": "1.0",
                           "Content-Type": "text/plain; charset=UTF-8", "Content-Transfer-Encoding": "8bit",
                           "Plural-Forms": PLURALS.get(lang, "nplurals=2; plural=(n != 1);")}
            existing = {(e.msgctxt, e.msgid, e.msgid_plural or None): e for e in po}
            for (ctx, msgid, plural), where in sorted(found.items(), key=lambda kv: kv[0][1]):
                entry = existing.get((ctx, msgid, plural))
                if entry is None:
                    entry = polib.POEntry(msgctxt=ctx, msgid=msgid, msgstr="", msgid_plural=plural or "",
                                          msgstr_plural={0: "", 1: ""} if plural else {})
                    po.append(entry)
                    existing[(ctx, msgid, plural)] = entry
                entry.occurrences = [(w, "") for w in sorted(where)][:4]
                entry.obsolete = False
                tr = fill.get(msgid, {}).get(lang)
                if tr:
                    if plural:
                        one, many = (tr if isinstance(tr, list) else [tr, tr])
                        entry.msgstr_plural = {0: one, 1: many}
                    else:
                        entry.msgstr = tr
                    if "fuzzy" in entry.flags:
                        entry.flags.remove("fuzzy")
            for key, entry in existing.items():  # text no longer on the site
                if key not in found:
                    entry.obsolete = True
            po.save(str(po_path))
            po.save_as_mofile(str(folder / "django.mo"))
            done = sum(1 for e in po if not e.obsolete and e.translated())
            total = sum(1 for e in po if not e.obsolete)
            self.stdout.write(f"{lang}: {done}/{total} translated")
            if opts["missing"]:
                for e in po:
                    if not e.obsolete and not e.translated():
                        self.stdout.write(f"   - {e.msgid[:100]!r}")
