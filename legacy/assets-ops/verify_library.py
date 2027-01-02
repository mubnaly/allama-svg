#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_library.py — بوابة قبل ما المكتبة تفتح للعامة.

بيقارن العدد المتوقع (expected.json) بالفعلي من /stats، وبيطلع كل فرق بالنوع
وبالترخيص. أي فرق = exit 1، والرسالة بتقول إيه الناقص بالظبط.

  python3 verify_library.py --base https://assets.allama.online [--expected expected.json]
"""
import argparse, json, sys, urllib.request


UA = {"User-Agent": "allama-verify/1.0 (+https://allama.online)"}


def get(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read().decode())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://assets.allama.online")
    ap.add_argument("--expected", default="expected.json")
    a = ap.parse_args()
    exp = json.load(open(a.expected, encoding="utf-8"))
    live = get(a.base.rstrip("/") + "/stats")
    problems = []

    if live["total"] != exp["total"]:
        problems.append("الإجمالي: متوقع %d · فعلي %d (فرق %+d)"
                        % (exp["total"], live["total"], live["total"] - exp["total"]))

    for kind in ("by_type", "by_license"):
        for k, v in exp[kind].items():
            got = live.get(kind, {}).get(k, 0)
            if got != v:
                problems.append("%s.%s: متوقع %d · فعلي %d (فرق %+d)" % (kind, k, v, got, got - v))
        for k, v in live.get(kind, {}).items():
            if k not in exp[kind] and v:
                problems.append("%s.%s: مش في المرجع · فعلي %d" % (kind, k, v))

    print(json.dumps({"base": a.base, "expected_total": exp["total"], "live_total": live["total"],
                      "problems": problems}, ensure_ascii=False, indent=1))
    if problems:
        print("\n✗ المكتبة مش مطابقة — ماتفتحش.", file=sys.stderr)
        return 1
    print("\n✓ مطابقة تامة — تنفع تفتح.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
