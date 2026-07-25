// Tiny, dependency-free markdown renderer for chat messages.
// Cosmetic only: it escapes all HTML first, then applies a safe subset of
// markdown (headings, bold/italic, inline + fenced code, lists, links).

function escapeHtml(s: string): string {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

// Inline formatting, applied to already-escaped text.
function inline(s: string): string {
  s = s.replace(/`([^`]+)`/g, (_m, c) => `<code>${c}</code>`);
  s = s.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  s = s.replace(/(^|[^*])\*([^*\n]+)\*/g, "$1<em>$2</em>");
  s = s.replace(/(^|[^_\w])_([^_\n]+)_/g, "$1<em>$2</em>");
  // Only http(s)/mailto links; the URL is already HTML-escaped, so a quote in
  // it becomes &quot; and can't break out of the href attribute.
  s = s.replace(
    /\[([^\]]+)\]\((https?:\/\/[^\s)]+|mailto:[^\s)]+)\)/g,
    '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>'
  );
  return s;
}

// Split a table row into trimmed cells, tolerating optional outer pipes.
function cells(row: string): string[] {
  return row
    .trim()
    .replace(/^\|/, "")
    .replace(/\|$/, "")
    .split("|")
    .map((c) => c.trim());
}

// A GFM separator row: every cell is dashes with optional alignment colons.
function isSep(l: string): boolean {
  if (!l.includes("|")) return false;
  const cs = cells(l);
  return cs.length > 0 && cs.every((c) => /^:?-{1,}:?$/.test(c));
}

function render(src: string): string {
  const lines = escapeHtml(src).replace(/\r\n/g, "\n").split("\n");
  const out: string[] = [];
  let list: "ul" | "ol" | null = null;
  let i = 0;

  const closeList = () => {
    if (list) {
      out.push(`</${list}>`);
      list = null;
    }
  };

  // A table starts where a header row is followed by a separator row.
  const startsTable = (idx: number) =>
    idx + 1 < lines.length && lines[idx].includes("|") && isSep(lines[idx + 1]);

  const special = (l: string) =>
    /^```/.test(l) ||
    /^#{1,6}\s/.test(l) ||
    /^\s*[-*]\s+/.test(l) ||
    /^\s*\d+\.\s+/.test(l);

  while (i < lines.length) {
    const line = lines[i];

    if (/^```/.test(line)) {
      closeList();
      const body: string[] = [];
      i++;
      while (i < lines.length && !/^```/.test(lines[i])) body.push(lines[i++]);
      i++; // closing fence
      out.push(`<pre><code>${body.join("\n")}</code></pre>`);
      continue;
    }

    const h = line.match(/^(#{1,6})\s+(.*)$/);
    if (h) {
      closeList();
      const level = h[1].length;
      out.push(`<h${level}>${inline(h[2])}</h${level}>`);
      i++;
      continue;
    }

    const ul = line.match(/^\s*[-*]\s+(.*)$/);
    if (ul) {
      if (list !== "ul") {
        closeList();
        out.push("<ul>");
        list = "ul";
      }
      out.push(`<li>${inline(ul[1])}</li>`);
      i++;
      continue;
    }

    const ol = line.match(/^\s*\d+\.\s+(.*)$/);
    if (ol) {
      if (list !== "ol") {
        closeList();
        out.push("<ol>");
        list = "ol";
      }
      out.push(`<li>${inline(ol[1])}</li>`);
      i++;
      continue;
    }

    if (startsTable(i)) {
      closeList();
      const header = cells(line);
      const aligns = cells(lines[i + 1]).map((c) => {
        const l = c.startsWith(":");
        const r = c.endsWith(":");
        return l && r ? "center" : r ? "right" : l ? "left" : "";
      });
      i += 2;
      const body: string[][] = [];
      while (i < lines.length && lines[i].trim() !== "" && lines[i].includes("|")) {
        body.push(cells(lines[i++]));
      }
      const attr = (idx: number) =>
        aligns[idx] ? ` style="text-align:${aligns[idx]}"` : "";
      const head = header
        .map((h, idx) => `<th${attr(idx)}>${inline(h)}</th>`)
        .join("");
      const rows = body
        .map(
          (r) =>
            `<tr>${header
              .map((_h, idx) => `<td${attr(idx)}>${inline(r[idx] ?? "")}</td>`)
              .join("")}</tr>`
        )
        .join("");
      out.push(
        `<div class="md-table"><table><thead><tr>${head}</tr></thead><tbody>${rows}</tbody></table></div>`
      );
      continue;
    }

    if (line.trim() === "") {
      closeList();
      i++;
      continue;
    }

    // Paragraph: gather consecutive plain lines, join soft breaks with <br/>.
    closeList();
    const para = [line];
    i++;
    while (
      i < lines.length &&
      lines[i].trim() !== "" &&
      !special(lines[i]) &&
      !startsTable(i)
    ) {
      para.push(lines[i++]);
    }
    out.push(`<p>${para.map(inline).join("<br/>")}</p>`);
  }

  closeList();
  return out.join("\n");
}

export default function Markdown({ text }: { text: string }) {
  return <div className="md" dangerouslySetInnerHTML={{ __html: render(text) }} />;
}
