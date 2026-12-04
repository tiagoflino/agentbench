import re


def parse_csv(text):
    if text.startswith("\ufeff"):
        text = text[1:]
    if text == "":
        return {"rows": [], "error": None}
    rows, row = [], []
    buf = []
    i, n = 0, len(text)
    line, col = 1, 1
    in_quotes = False
    field_started_quote = False
    after_quote = False
    saw_any = False

    def err(code, ln, cl):
        return {"rows": None, "error": {"code": code, "line": ln, "col": cl}}

    while i < n:
        ch = text[i]
        if in_quotes:
            if ch == '"':
                if i + 1 < n and text[i + 1] == '"':
                    buf.append('"')
                    i += 2
                    col += 2
                    continue
                in_quotes = False
                after_quote = True
                i += 1
                col += 1
                continue
            buf.append(ch)
            if ch == "\n":
                line += 1
                col = 1
            elif ch == "\r":
                if i + 1 < n and text[i + 1] == "\n":
                    buf.append("\n")
                    i += 2
                    line += 1
                    col = 1
                    continue
                return err("lone_cr", line, col)
            else:
                col += 1
            i += 1
            continue
        if after_quote:
            if ch == ",":
                row.append("".join(buf))
                buf = []
                after_quote = False
                saw_any = True
                i += 1
                col += 1
                continue
            if ch == "\r" or ch == "\n":
                row.append("".join(buf))
                buf = []
                rows.append(row)
                row = []
                after_quote = False
                if ch == "\r":
                    if i + 1 < n and text[i + 1] == "\n":
                        i += 2
                    else:
                        i += 1
                else:
                    i += 1
                line += 1
                col = 1
                continue
            return err("char_after_quote", line, col)
        if ch == '"':
            if buf:
                return err("unexpected_quote", line, col)
            in_quotes = True
            field_started_quote = True
            i += 1
            col += 1
            continue
        if ch == ",":
            row.append("".join(buf))
            buf = []
            saw_any = True
            i += 1
            col += 1
            continue
        if ch == "\r" or ch == "\n":
            row.append("".join(buf))
            buf = []
            rows.append(row)
            row = []
            if ch == "\r":
                if i + 1 < n and text[i + 1] == "\n":
                    i += 2
                else:
                    return err("lone_cr", line, col)
            else:
                i += 1
            line += 1
            col = 1
            continue
        buf.append(ch)
        i += 1
        col += 1

    if in_quotes:
        return err("unterminated_quote", line, col)
    if after_quote or buf or row:
        row.append("".join(buf))
        rows.append(row)
    return {"rows": rows, "error": None}
