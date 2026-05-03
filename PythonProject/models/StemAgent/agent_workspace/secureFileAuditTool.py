from langchain.tools import tool
import re
import json
import math
from typing import List, Dict, Any

USER_INPUT_TOKENS = re.compile(r"\\b(request|req|params|param|query|body|input|argv|stdin|form|Form|QueryString|$_GET|$_POST|$_REQUEST|process\\.env|os\\.environ|ctx\\.request|event|context)\\b", re.IGNORECASE)

# Common secret patterns (evidence-based, high precision)
SECRET_PATTERNS = [
    ("AWS Access Key", re.compile(r"AKIA[0-9A-Z]{16}"), "+Info", 8.5),
    ("AWS Secret Key", re.compile(r"(?i)aws(.{0,20})?(secret|access)[-_ ]?key(.{0,10})?['\"]?\s*[:=]\s*['\"][A-Za-z0-9/+=]{40}['\"]"), "+Info", 9.0),
    ("Google API Key", re.compile(r"AIza[0-9A-Za-z\\-_]{35}"), "+Info", 7.5),
    ("Slack Token", re.compile(r"xox[baprs]-[0-9A-Za-z-]{10,}"), "+Info", 8.0),
    ("GitHub Token", re.compile(r"ghp_[A-Za-z0-9]{36}"), "+Info", 8.5),
    ("Private Key Block", re.compile(r"-----BEGIN (RSA|DSA|EC|OPENSSH|PGP) PRIVATE KEY-----"), "+Info", 10.0),
    ("JWT-like Token", re.compile(r"eyJ[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+"), "+Info", 6.5),
    ("Generic API Key Var", re.compile(r"(?i)\b(API[_-]?KEY|SECRET|TOKEN|PASSWORD|PWD|PASS)\b\s*[:=]\s*['\"][^'\"]{12,}['\"]"), "+Info", 7.0),
]

# Injection and exec risk patterns
INJECTION_PATTERNS = [
    ("SQL string concatenation", re.compile(r"(?i)\b(SELECT|INSERT|UPDATE|DELETE|WHERE|FROM|JOIN)\b.*(\+|%s|format\(|f[\'\"])"), "Exec Code", 7.0),
    ("Direct SQL execute with f/format", re.compile(r"(?i)execute\s*\(.*(f[\'\"]|format\(|\+)"), "Exec Code", 7.5),
    ("Command via os.system/subprocess shell=True", re.compile(r"(?i)(os\.system|subprocess\.(Popen|call|run)).*shell\s*=\s*True"), "Exec Code", 8.5),
    ("Node exec/execSync", re.compile(r"child_process\.(exec|execSync)\s*\("), "Exec Code", 8.0),
    ("Java Runtime exec", re.compile(r"Runtime\.getRuntime\(\)\.exec\("), "Exec Code", 8.0),
    ("PowerShell Invoke-Expression", re.compile(r"(?i)Invoke-Expression\s*\("), "Exec Code", 8.0),
    ("Eval on dynamic input", re.compile(r"\beval\s*\(.*\+|format\(|f[\'\"]"), "Exec Code", 7.5),
    ("Path traversal patterns", re.compile(r"\.\./|\.\.\\"), "+Info", 6.0),
]

# Insecure configuration patterns
CONFIG_PATTERNS = [
    ("Debug enabled", re.compile(r"(?i)\bDEBUG\b\s*[:=]\s*(true|1)"), "+Info", 6.5),
    ("SSL/TLS verify disabled", re.compile(r"(?i)\b(verify|ssl_verify|insecure)\b\s*[:=]\s*(false|0|no)"), "+Info", 7.0),
    ("CORS allows all", re.compile(r"(?i)(CORS_.*\*|Access-Control-Allow-Origin\s*[:=]\s*['\"]\*['\"])"), "+Info", 6.5),
    ("Bind to 0.0.0.0", re.compile(r"(?i)\b(bind|host|listen)\b\s*[:=]\s*['\"]?0\.0\.0\.0['\"]?"), "+Info", 5.5),
    ("Hardcoded credentials", re.compile(r"(?i)\b(user(name)?|admin|login)\b\s*[:=]\s*['\"][^'\"]{3,}['\"][^\n]*\b(pass|pwd|password)\b\s*[:=]\s*['\"][^'\"]{3,}['\"]"), "+Info", 8.0),
]

# Malware/backdoor and obfuscation indicators
MALWARE_PATTERNS = [
    ("Base64 decode then eval/exec (same line)", re.compile(r"(?i)(base64\.(b64decode|b64decode\()|atob\(|Buffer\.from\(.*base64).*(eval|exec)"), "Exec Code", 9.0),
    ("Base64 decode and eval nearby", re.compile(r"(?i)(eval|exec).{0,80}(base64\.(b64decode|b64decode\()|atob\(|Buffer\.from\(.*base64))"), "Exec Code", 8.5),
    ("Reverse shell snippet", re.compile(r"(?i)(bash\s+-i\s+.*(/dev/tcp|/dev/udp)|nc\s+.*\s+-e\s+|powershell\s+-e|Invoke-WebRequest\s+.*\|\s*iex)"), "Exec Code, +Priv", 9.5),
    ("Windows persistence keys", re.compile(r"(?i)HK(LM|CU)\\\\Software\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Run"), "+Priv", 8.0),
    ("Process injection APIs", re.compile(r"(?i)(VirtualAlloc|WriteProcessMemory|CreateRemoteThread)"), "+Priv, Exec Code", 9.0),
]

# Potential DoS regex and C/C++ memory-corruption prone functions
DOS_PATTERNS = [
    ("Potential catastrophic regex (nested quantifiers)", re.compile(r"\((?:[^()]*|\([^()]*\))*\)\+.*\+"), "DoS", 4.5),
]

UNSAFE_C_PATTERNS = [
    ("Unsafe C function: gets", re.compile(r"\bgets\s*\("), "Overflow, Mem. Corr.", 8.5),
    ("Unsafe C function: strcpy/strcat", re.compile(r"\b(strcpy|strcat)\s*\("), "Overflow, Mem. Corr.", 8.0),
    ("Unsafe C function: sprintf without bounds", re.compile(r"\bsprintf\s*\("), "Overflow, Mem. Corr.", 7.5),
    ("Unsafe scanf %s", re.compile(r"\bscanf\s*\(\s*\"%s\""), "Overflow, Mem. Corr.", 7.5),
]

MINIFIED_JS_HINT = re.compile(r"function\(|=>|var |let |const |")


def _shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq = {}
    for ch in s:
        freq[ch] = freq.get(ch, 0) + 1
    l = len(s)
    return -sum((c/l) * math.log2(c/l) for c in freq.values())


def _safe_snippet(line: str, max_len: int = 220) -> str:
    s = line.strip().replace("\t", " ")
    if len(s) <= max_len:
        return s
    return s[:max_len] + "..."


def _detect_minified_js(lines: List[str]) -> bool:
    if not lines:
        return False
    avg_len = sum(len(l) for l in lines) / max(1, len(lines))
    long_lines = sum(1 for l in lines if len(l) > 300)
    indicators = 0
    if avg_len > 200:
        indicators += 1
    if long_lines > max(2, len(lines)//5):
        indicators += 1
    # presence of JS tokens
    if sum(1 for l in lines[:50] if MINIFIED_JS_HINT.search(l)) > 0:
        indicators += 1
    return indicators >= 2


def _file_type_from_name(name: str) -> str:
    n = (name or "").lower()
    for ext, ftype in [
        (".py", "python"), (".js", "javascript"), (".ts", "typescript"), (".php", "php"),
        (".sh", "shell"), (".ps1", "powershell"), (".rb", "ruby"), (".java", "java"),
        (".go", "go"), (".c", "c"), (".cpp", "cpp"), (".h", "c-header"), (".cs", "csharp"),
        (".json", "json"), (".yml", "yaml"), (".yaml", "yaml"), (".ini", "ini"),
        (".env", "dotenv"), (".sql", "sql"), (".txt", "text"), (".config", "config"),
    ]:
        if n.endswith(ext):
            return ftype
    return "unknown"


def _add_finding(findings: List[Dict[str, Any]], lno: int, ftype: str, desc: str, snippet: str, category: str, score: float, evidence: str = ""):
    findings.append({
        "line": lno,
        "type": ftype,
        "description": desc,
        "snippet": snippet,
        "category": category,
        "score": round(float(max(0.0, min(10.0, score))), 2),
        "evidence": evidence or snippet
    })


@tool
def secure_file_audit(file_content: str, filename: str = "") -> str:
    """Static security audit for a single file. Input: file_content (string of the file), optional filename to help detect language. Output: JSON string with fields: filename, file_type, overall_threat_level [0-10], overall_category, findings[]. Each finding includes type, description, snippet, line, category, score. Designed to minimize false positives and base results strictly on evidence found in the file."""
    try:
        res: Dict[str, Any] = {
            "filename": filename or "",
            "file_type": _file_type_from_name(filename or ""),
            "overall_threat_level": 0.0,
            "overall_category": "Safe",
            "findings": []
        }
        if not isinstance(file_content, str):
            return json.dumps({"error": "file_content must be a string"})

        lines = file_content.splitlines()

        # 1) Secrets and sensitive data detection
        for i, line in enumerate(lines, start=1):
            for pname, preg, cat, base in SECRET_PATTERNS:
                try:
                    for m in preg.finditer(line):
                        bonus = 0.0
                        # If secret is in environment or config var, slightly higher
                        if re.search(r"(?i)secret|token|key|password|pwd|pass", line):
                            bonus += 0.5
                        _add_finding(res["findings"], i, "Hardcoded Secret", f"{pname} detected", _safe_snippet(line), cat, base + bonus, m.group(0))
                except Exception:
                    continue

        # Additional entropy-based secret hints (guarded for FP): variables with long high-entropy literals
        assign_re = re.compile(r"(?i)\b([A-Za-z_][A-Za-z0-9_]*)\b\s*[:=]\s*['\"]([A-Za-z0-9_\-\./+=]{16,})['\"]")
        for i, line in enumerate(lines, start=1):
            for m in assign_re.finditer(line):
                val = m.group(2)
                ent = _shannon_entropy(val)
                if ent >= 4.0 and not re.match(r"^[A-Za-z0-9_\-]{16,}$", val):
                    # Exclude common-looking IDs
                    _add_finding(res["findings"], i, "High-entropy literal", f"Potential secret in variable '{m.group(1)}' (entropy={ent:.2f})", _safe_snippet(line), "+Info", 6.5, val)

        # 2) Injection and command/exec risks
        for i, line in enumerate(lines, start=1):
            for iname, ireg, cat, base in INJECTION_PATTERNS:
                if ireg.search(line):
                    score = base
                    if USER_INPUT_TOKENS.search(line):
                        score += 1.0
                    # Neighboring context
                    ctx = "\n".join(lines[max(0, i-2):min(len(lines), i+1)])
                    if USER_INPUT_TOKENS.search(ctx):
                        score += 0.5
                    _add_finding(res["findings"], i, "Injection/Exec Risk", iname, _safe_snippet(line), cat, score)

        # 3) Insecure configuration
        for i, line in enumerate(lines, start=1):
            for cname, creg, cat, base in CONFIG_PATTERNS:
                if creg.search(line):
                    _add_finding(res["findings"], i, "Insecure Configuration", cname, _safe_snippet(line), cat, base)

        # 4) Malware/backdoor indicators
        for i, line in enumerate(lines, start=1):
            for mname, mreg, cat, base in MALWARE_PATTERNS:
                if mreg.search(line):
                    _add_finding(res["findings"], i, "Malware/Backdoor Indicator", mname, _safe_snippet(line), cat, base)

        # 5) Potential DoS patterns
        for i, line in enumerate(lines, start=1):
            for dname, dreg, cat, base in DOS_PATTERNS:
                if dreg.search(line):
                    _add_finding(res["findings"], i, "Potential DoS Pattern", dname, _safe_snippet(line), cat, base)

        # 6) Unsafe C/C++ functions
        if res["file_type"] in ("c", "cpp", "c-header") or any(re.search(r"\b(#include|int\s+main\s*\()", l) for l in lines[:20]):
            for i, line in enumerate(lines, start=1):
                for uname, ureg, cat, base in UNSAFE_C_PATTERNS:
                    if ureg.search(line):
                        _add_finding(res["findings"], i, "Unsafe memory operation", uname, _safe_snippet(line), cat, base)

        # 7) Obfuscation/minified JS hints
        if res["file_type"] in ("javascript", "typescript") and _detect_minified_js(lines):
            _add_finding(res["findings"], 0, "Obfuscation/Minified", "Heuristics suggest minified or obfuscated JS. Review for hidden logic.", "", "+Info", 5.0)

        # Aggregate categories and compute overall threat level
        if res["findings"]:
            overall = 0.0
            cats = set()
            for f in res["findings"]:
                overall = max(overall, float(f.get("score", 0.0)))
                for c in [c.strip() for c in str(f.get("category", "")).split(",") if c.strip()]:
                    cats.add(c)
            res["overall_threat_level"] = round(overall, 2)
            res["overall_category"] = ", ".join(sorted(cats)) if cats else "Safe"
        else:
            res["overall_threat_level"] = 0.0
            res["overall_category"] = "Safe"

        return json.dumps(res, ensure_ascii=False)
    except Exception as e:
        try:
            return json.dumps({"error": str(e)})
        except Exception:
            return '{"error": "unexpected error"}'
