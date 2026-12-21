from pathlib import Path
import re

root = Path("extracted/FlowStudy-Android-Lollipop")
java = root / "app/src/main/java/com/flowstudy/app"

codec = java / "MermaidCodec.java"
s = codec.read_text(encoding="utf-8")
start = s.index("    private static final Pattern DIR_PATTERN")
end = s.index("\n\n    public static String toMermaid", start)
decls = r'''    private static final Pattern DIR_PATTERN = Pattern.compile("^(?:flowchart|graph)\\s+(TD|TB|LR|RL|BT)\\b", Pattern.CASE_INSENSITIVE);
    private static final Pattern SUB_PATTERN = Pattern.compile("^subgraph\\s+(.+)$", Pattern.CASE_INSENSITIVE);
    private static final Pattern STYLE_PATTERN = Pattern.compile("^style\\s+([A-Za-z0-9_]+)\\s+fill:#([0-9a-fA-F]{6})", Pattern.CASE_INSENSITIVE);
    private static final Pattern NOTE_PATTERN = Pattern.compile("^%%\\s*note\\s+([A-Za-z0-9_]+)\\s*:\\s*(.*)$", Pattern.CASE_INSENSITIVE);
    private static final Pattern TABLE_PATTERN = Pattern.compile("^\\\\s*\\\\|.*\\\\|\\\\s*$");
    private static final Pattern EDGE_PATTERN = Pattern.compile("^(.+?)\\s*(-->|-\\.->|==>)\\s*(?:\\|([^|]*)\\|)?\\s*(.+)$");
    private static final Pattern P_CIRCLE = Pattern.compile("^([A-Za-z0-9_]+)\\s*\\(\\((.+)\\)\\)$");
    private static final Pattern P_RECT = Pattern.compile("^([A-Za-z0-9_]+)\\s*\\[(.+)\\]$");
    private static final Pattern P_ROUND = Pattern.compile("^([A-Za-z0-9_]+)\\s*\\((.+)\\)$");
    private static final Pattern P_DIAMOND = Pattern.compile("^([A-Za-z0-9_]+)\\s*\\{(.+)\\}$");
    private static final Pattern P_BARE = Pattern.compile("^([A-Za-z0-9_]+)$");

    private static NodeMeasurer defaultMeasurer() {
        return new NodeMeasurer() {
            @Override public float getWidth(FlowGraph.Node n) {
                int len = n.label == null ? 6 : Math.min(28, n.label.length());
                float w = Math.max(200f, len * 15f + 70f);
                if (n.hasTable()) w = Math.max(w, n.tableRows.get(0).size() * 125f + 46f);
                if (n.hasImage()) w = Math.max(w, 300f);
                return w;
            }
            @Override public float getHeight(FlowGraph.Node n) {
                int lines = n.label == null ? 1 : Math.max(1, (int) Math.ceil(n.label.length() / 24.0));
                float h = Math.max(84f, lines * 36f + 48f);
                if (n.hasTable()) h += 16f + n.tableRows.size() * 34f;
                if (n.hasImage()) h += 16f + 180f;
                return h;
            }
        };
    }'''
s = s[:start] + decls + s[end:]

a = s.index("    public static String toMermaid")
b = s.index("\n    private static ParsedToken parseToken", a)
serializer = r'''    public static String toMermaid(FlowGraph.Chart chart) {
        StringBuilder sb = new StringBuilder();
        sb.append("flowchart ").append(chart.direction == null ? "TD" : chart.direction).append("\n");
        Map<String, List<FlowGraph.Node>> grouped = new LinkedHashMap<>();
        List<FlowGraph.Node> ungrouped = new ArrayList<>();
        for (FlowGraph.Node n : chart.nodes) {
            String g = n.group == null ? "" : n.group.trim();
            if (g.isEmpty()) ungrouped.add(n);
            else {
                List<FlowGraph.Node> list = grouped.get(g);
                if (list == null) { list = new ArrayList<>(); grouped.put(g, list); }
                list.add(n);
            }
        }
        for (FlowGraph.Node n : ungrouped) sb.append("  ").append(formatNode(n)).append("\n");
        for (Map.Entry<String, List<FlowGraph.Node>> entry : grouped.entrySet()) {
            sb.append("  subgraph ").append(entry.getKey()).append("\n");
            for (FlowGraph.Node n : entry.getValue()) sb.append("    ").append(formatNode(n)).append("\n");
            sb.append("  end\n");
        }
        for (FlowGraph.Edge e : chart.edges) {
            String arrow = "-->";
            if ("dashed".equals(e.style)) arrow = "-.->";
            else if ("thick".equals(e.style)) arrow = "==>";
            sb.append("  ").append(e.from).append(" ").append(arrow);
            if (e.label != null && !e.label.trim().isEmpty()) sb.append("|").append(e.label.trim()).append("|");
            sb.append(" ").append(e.to).append("\n");
        }
        for (FlowGraph.Node n : chart.nodes) {
            sb.append("  style ").append(n.id).append(" fill:#")
              .append(String.format("%06X", (0xFFFFFF & n.color))).append("\n");
        }
        for (FlowGraph.Node n : chart.nodes) {
            if (n.note != null && !n.note.trim().isEmpty())
                sb.append("  %% note ").append(n.id).append(": ")
                  .append(n.note.replace("\n", " ").trim()).append("\n");
        }
        return sb.toString().trim();
    }

    private static String formatNode(FlowGraph.Node n) {
        String safe = (n.label == null ? n.id : n.label)
                .replaceAll("[\\[\\]\\(\\)\\{\\}]", "")
                .replaceAll("\\r?\\n", "<br/>");
        if ("rounded".equals(n.shape)) return n.id + "(" + safe + ")";
        if ("diamond".equals(n.shape)) return n.id + "{" + safe + "}";
        if ("circle".equals(n.shape)) return n.id + "((" + safe + "))";
        return n.id + "[" + safe + "]";
    }
'''
s = s[:a] + serializer + s[b:]
# Correct the Java source's newline escapes and malformed HTML-break conversion.
a = s.index("    public static String toMermaid")
b = s.index("    private static ParsedToken parseToken", a)
seg = s[a:b].replace(r"\\n", r"\n")
s = s[:a] + seg + s[b:]
bs = chr(92)
def replace_through_semicolon(source, prefix, replacement):
    start = source.index(prefix)
    end = source.index(";", start) + 1
    return source[:start] + replacement + source[end:]

s = replace_through_semicolon(
    s, "pt.label = label == null",
    'pt.label = label == null ? null : label.replaceAll("(?i)<br' + bs + bs + 's*/?>", "' + bs + 'n");'
)
s = re.sub(r'activeGroup = subm\.group\(1\).*?;',
           lambda _: r'activeGroup = subm.group(1).trim().replace("\"", "");',
           s, count=1)
codec.write_text(s, encoding="utf-8")

main = java / "MainActivity.java"
m = main.read_text(encoding="utf-8")
m = re.sub(r'\{\"\+ Group\", \"subgraph GroupName.*?end\"\}',
           lambda _: r'{"+ Group", "subgraph GroupName\n  G1[Item]\nend"}',
           m, count=1, flags=re.S)
m = m.replace(' + "\n  " + pair[1];', ' + "\\n  " + pair[1];')
for old, new in [
    ('toast("Saved "" + currentChart.title + """);', 'toast("Saved \\"" + currentChart.title + "\\"");'),
    ('toast("Created "" + title + """);', 'toast("Created \\"" + title + "\\"");'),
    ('toast("Duplicated "" + c.title + """);', 'toast("Duplicated \\"" + c.title + "\\"");'),
]:
    m = m.replace(old, new)
main.write_text(m, encoding="utf-8")

canvas = java / "FlowCanvasView.java"
c = canvas.read_text(encoding="utf-8")
c = replace_through_semicolon(
    c, 'String text = (rawText == null',
    'String text = (rawText == null ? "" : rawText).replaceAll("(?i)<br' + bs + bs + 's*/?>", "' + bs + 'n");'
)
c = c.replace('text.split("\\r?\\n", -1)', 'text.split("\\\\r?\\\\n", -1)')
c = c.replace('trimmed.split("\\s+")', 'trimmed.split("\\\\s+")')
canvas.write_text(c, encoding="utf-8")

storage = java / "StorageManager.java"
st = storage.read_text(encoding="utf-8")
st = re.sub(r'n\.label\.replace\("\s*\n\s*", " "\)',
            lambda _: 'n.label.replace("\\\\n", " ")', st, count=1)
storage.write_text(st, encoding="utf-8")



# Repair broken Java string literals introduced by the uploaded archive.
def repair_java_string_literals(path):
    source = path.read_text(encoding="utf-8")
    out = []
    i = 0
    in_string = False
    in_line_comment = False
    in_block_comment = False
    slash = chr(92)

    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""

        if in_line_comment:
            out.append(ch)
            if ch == chr(10):
                in_line_comment = False
            i += 1
            continue

        if in_block_comment:
            out.append(ch)
            if ch == "*" and nxt == "/":
                out.append(nxt)
                i += 2
                in_block_comment = False
            else:
                i += 1
            continue

        if in_string:
            if ch == chr(10):
                out.append(slash + "n")
                i += 1
                continue
            if ch == slash:
                if nxt == "|":
                    out.append(slash + slash + "|")
                    i += 2
                elif nxt:
                    out.append(ch)
                    out.append(nxt)
                    i += 2
                else:
                    out.append(ch)
                    i += 1
                continue
            out.append(ch)
            if ch == '"':
                in_string = False
            i += 1
            continue

        if ch == "/" and nxt == "/":
            out.extend([ch, nxt])
            i += 2
            in_line_comment = True
            continue
        if ch == "/" and nxt == "*":
            out.extend([ch, nxt])
            i += 2
            in_block_comment = True
            continue
        if ch == '"':
            in_string = True
        out.append(ch)
        i += 1

    repaired = "".join(out)
    if repaired != source:
        path.write_text(repaired, encoding="utf-8")
        print("Repaired Java string literals:", path)

for java_file in java.rglob("*.java"):
    repair_java_string_literals(java_file)

print("Android source repair completed.")
