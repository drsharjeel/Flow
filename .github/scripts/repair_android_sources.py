from pathlib import Path
import re

root = Path("extracted/FlowStudy-Android-Lollipop")
java = root / "app/src/main/java/com/flowstudy/app"
codec = java / "MermaidCodec.java"
s = codec.read_text()

# Replace malformed regex declarations with Java 8-compatible escaped patterns.
start = s.index("    private static final Pattern DIR_PATTERN")
end = s.index("\n\n    public static String toMermaid", start)
decls = r'''    private static final Pattern DIR_PATTERN = Pattern.compile("^(?:flowchart|graph)\\s+(TD|TB|LR|RL|BT)\\b", Pattern.CASE_INSENSITIVE);
    private static final Pattern STYLE_PATTERN = Pattern.compile("^style\\s+([A-Za-z0-9_]+)\\s+fill:#([0-9a-fA-F]{6})", Pattern.CASE_INSENSITIVE);
    private static final Pattern NOTE_PATTERN = Pattern.compile("^%%\\s*note\\s+([A-Za-z0-9_]+)\\s*:\\s*(.*)$", Pattern.CASE_INSENSITIVE);
    private static final Pattern EDGE_PATTERN = Pattern.compile("^(.+?)\\s*(-->|-\\.->|==>)\\s*(?:\\|([^|]*)\\|)?\\s*(.+)$");
    private static final Pattern P_CIRCLE = Pattern.compile("^([A-Za-z0-9_]+)\\s*\\(\\((.+)\\)\\)$");
    private static final Pattern P_RECT = Pattern.compile("^([A-Za-z0-9_]+)\\s*\\[(.+)\\]$");
    private static final Pattern P_ROUND = Pattern.compile("^([A-Za-z0-9_]+)\\s*\\((.+)\\)$");
    private static final Pattern P_DIAMOND = Pattern.compile("^([A-Za-z0-9_]+)\\s*\\{(.+)\\}$");
    private static final Pattern P_BARE = Pattern.compile("^([A-Za-z0-9_]+)$");'''
s = s[:start] + decls + s[end:]

# Rebuild the serializer, whose newline string literals were split across physical lines.
a = s.index("    public static String toMermaid")
b = s.index("\n    private static String formatNode", a)
serializer = r'''    public static String toMermaid(FlowGraph.Chart chart) {
        StringBuilder sb = new StringBuilder();
        sb.append("flowchart ").append(chart.direction == null ? "TD" : chart.direction).append("\n");
        for (FlowGraph.Node n : chart.nodes) {
            sb.append("  ").append(formatNode(n)).append("\n");
        }
        for (FlowGraph.Edge e : chart.edges) {
            String arrow = "-->";
            if ("dashed".equals(e.style)) arrow = "-.->";
            else if ("thick".equals(e.style)) arrow = "==>";
            sb.append("  ").append(e.from).append(" ").append(arrow);
            if (e.label != null && !e.label.trim().isEmpty()) {
                sb.append("|").append(e.label.trim()).append("|");
            }
            sb.append(" ").append(e.to).append("\n");
        }
        for (FlowGraph.Node n : chart.nodes) {
            sb.append("  style ").append(n.id).append(" fill:#")
              .append(String.format("%06X", (0xFFFFFF & n.color))).append("\n");
        }
        for (FlowGraph.Node n : chart.nodes) {
            if (n.note != null && !n.note.trim().isEmpty()) {
                sb.append("  %% note ").append(n.id).append(": ")
                  .append(n.note.replace("\n", " ").trim()).append("\n");
            }
        }
        return sb.toString().trim();
    }
'''
s = s[:a] + serializer + s[b:]

s = re.sub(r'    private static String formatNode\(FlowGraph\.Node n\) \{.*?\n    \}', r'''    private static String formatNode(FlowGraph.Node n) {
        String safe = (n.label == null ? n.id : n.label).replaceAll("[\\\\[\\\\]\\\\(\\\\)\\\\{\\\\}]", "");
        if ("rounded".equals(n.shape)) return n.id + "(" + safe + ")";
        if ("diamond".equals(n.shape)) return n.id + "{" + safe + "}";
        if ("circle".equals(n.shape)) return n.id + "((" + safe + "))";
        return n.id + "[" + safe + "]";
    }''', s, count=1, flags=re.S)
# Java 8 regex string for splitting lines.
s = s.replace('code.split("\\r?\\n")', 'code.split("\\\\r?\\\\n")')
codec.write_text(s)

main = java / "MainActivity.java"
m = main.read_text()
m = m.replace('String next = (cur.isEmpty() ? "flowchart " + currentChart.direction : cur) + "\n  " + pair[1];',
              'String next = (cur.isEmpty() ? "flowchart " + currentChart.direction : cur) + "\\n  " + pair[1];')
m = m.replace('toast("Saved "" + currentChart.title + """);', 'toast("Saved \\"" + currentChart.title + "\\"");')
m = m.replace('toast("Created "" + title + """);', 'toast("Created \\"" + title + "\\"");')
m = m.replace('toast("Duplicated "" + c.title + """);', 'toast("Duplicated \\"" + c.title + "\\"");')
main.write_text(m)
