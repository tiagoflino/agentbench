"""Reference implementations for t29 (HumanEval-inspired, procedural)."""
import re
from collections import Counter


def rle_encode(s: str) -> str:
    if not s:
        return ""
    out, prev, n = [], s[0], 1
    for ch in s[1:]:
        if ch == prev:
            n += 1
        else:
            out.append(f"{prev}{n}")
            prev, n = ch, 1
    out.append(f"{prev}{n}")
    return "".join(out)


def rle_decode(s: str) -> str:
    out = []
    for ch, num in re.findall(r"(.)(\d+)", s):
        out.append(ch * int(num))
    return "".join(out)


def balanced(s: str, pairs: str) -> bool:
    """pairs like '()[]{}' : even indices open, odd close."""
    opening = {pairs[i]: pairs[i + 1] for i in range(0, len(pairs), 2)}
    closing = {v: k for k, v in opening.items()}
    stack = []
    for ch in s:
        if ch in opening:
            stack.append(ch)
        elif ch in closing:
            if not stack or stack.pop() != closing[ch]:
                return False
    return not stack


def rotate(m):
    return [list(row) for row in zip(*m[::-1])]


def caesar(s: str, k: int, alphabet: str) -> str:
    n = len(alphabet)
    out = []
    for ch in s:
        if ch in alphabet:
            out.append(alphabet[(alphabet.index(ch) + k) % n])
        elif ch.swapcase() in alphabet:
            out.append(alphabet[(alphabet.index(ch.swapcase()) + k) % n].swapcase())
        else:
            out.append(ch)
    return "".join(out)


def top_k_words(text: str, k: int):
    words = re.findall(r"[a-z']+", text.lower())
    counts = Counter(words)
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [w for w, _ in ranked[:k]]


def merge_intervals(intervals):
    if not intervals:
        return []
    out = []
    for s, e in sorted(intervals):
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out


DIGITS = "0123456789abcdefghijklmnopqrstuvwxyz"


def base_convert(n: int, base: int) -> str:
    if not 2 <= base <= 36:
        raise ValueError("base")
    if n == 0:
        return "0"
    sign = "-" if n < 0 else ""
    n = abs(n)
    out = []
    while n:
        n, r = divmod(n, base)
        out.append(DIGITS[r])
    return sign + "".join(reversed(out))


def chunk_ranges(nums):
    if not nums:
        return ""
    parts = []
    start = prev = nums[0]
    for n in nums[1:]:
        if n == prev + 1:
            prev = n
            continue
        parts.append(f"{start}" if start == prev else f"{start}-{prev}")
        start = prev = n
    parts.append(f"{start}" if start == prev else f"{start}-{prev}")
    return ",".join(parts)


def parse_duration(s: str) -> int:
    units = {"h": 3600, "m": 60, "s": 1}
    parts = re.findall(r"(\d+)([hms])", s)
    if not parts or "".join(f"{n}{u}" for n, u in parts) != s:
        raise ValueError("duration")
    return sum(int(n) * units[u] for n, u in parts)


def sort_records(rows, keys):
    out = list(rows)
    for spec in reversed(keys):
        desc = spec.startswith("-")
        field = spec.lstrip("-")
        nones = [r for r in out if r.get(field) is None]
        rest = [r for r in out if r.get(field) is not None]
        rest.sort(key=lambda r: r[field], reverse=desc)
        out = rest + nones
    return out
