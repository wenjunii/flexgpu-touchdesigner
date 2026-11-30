"""Self-contained, static venue graphics for the optional program feeds."""

SURFACES = ("SINGLE", "LEFT", "CENTER", "RIGHT")
_ACCENTS = {
    "SINGLE": (0.42, 0.73, 0.99),
    "LEFT": (0.94, 0.53, 0.24),
    "CENTER": (0.31, 0.88, 0.67),
    "RIGHT": (0.64, 0.61, 0.98),
}

# Five columns by seven rows, top to bottom. A small in-shader alphabet keeps
# the label legible at every wall size and removes a dependency on local fonts.
_GLYPHS = {
    "C": (14, 17, 16, 16, 16, 17, 14),
    "E": (31, 16, 16, 30, 16, 16, 31),
    "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 14),
    "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (31, 4, 4, 4, 4, 4, 31),
    "L": (16, 16, 16, 16, 16, 16, 31),
    "N": (17, 25, 25, 21, 19, 19, 17),
    "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30),
    "T": (31, 4, 4, 4, 4, 4, 4),
}

_CARD = r"""
out vec4 fragColor;

float surfaceLabel(vec2 px, vec2 res) {
    float cell = max(1.0, floor(min(res.y / 68.0, res.x / (LABEL_W * 2.25))));
    vec2 anchor = floor(res * 0.5 - vec2(float(LABEL_W), 7.0) * cell * 0.5);
    ivec2 g = ivec2(floor((px - anchor) / cell));
    if (g.x < 0 || g.y < 0 || g.x >= LABEL_W || g.y >= 7 || g.x % 6 == 5) return 0.0;
    return float((LETTER_ROWS[(g.x / 6) * 7 + (6 - g.y)] >> uint(4 - g.x % 6)) & 1u);
}

void main() {
    vec2 uv = vUV.st;
    vec2 res = uTDOutputInfo.res.zw;
    vec2 px = uv * res;
    vec2 edge = min(px, res - px);
    vec2 units = vec2(16.0, 9.0);
    vec2 cell = fract(uv * units);
    vec2 grid = min(cell, 1.0 - cell) * res / units;
    vec3 dark = vec3(0.035, 0.047, 0.063);
    vec3 c = mix(dark, vec3(0.20, 0.25, 0.30), float(min(grid.x, grid.y) < 1.15));

    // Outer reference, 5% safe-area frame, and central registration marks.
    float inset = min(edge.x / res.x, edge.y / res.y);
    if (abs(inset - 0.05) < 1.45 / min(res.x, res.y)) c = vec3(0.57, 0.61, 0.65);
    if (edge.x < 4.0 || edge.y < 4.0) c = vec3(0.88, 0.92, 0.96);
    vec2 center = abs(uv - 0.5) * res;
    if (min(center.x, center.y) < 2.0) c = mix(c, ACCENT, 0.52);
    if (abs(uv.y - 0.5) < 0.086 && abs(uv.x - 0.5) < 0.29) c = dark;
    c = mix(c, ACCENT, surfaceLabel(px, res));

    // Up arrow and an asymmetric red top-left tab catch rotations/mirroring.
    float dx = abs(uv.x - 0.5) * res.x / res.y;
    if ((dx < 0.009 && uv.y > 0.72 && uv.y < 0.83) ||
        (uv.y >= 0.81 && uv.y < 0.885 && dx < 0.885 - uv.y)) c = vec3(0.92);
    if (uv.x > 0.065 && uv.x < 0.17 && uv.y > 0.86 && uv.y < 0.925) c = vec3(0.94, 0.23, 0.15);
    if (uv.x > 0.83 && uv.x < 0.935 && uv.y > 0.86 && uv.y < 0.925) c = ACCENT;
    if (uv.y > 0.11 && uv.y < 0.17 && uv.x > 0.25 && uv.x < 0.75) {
        float level = floor((uv.x - 0.25) * 16.0) / 7.0;
        c = vec3(level);
    }
    fragColor = TDOutputSwizzle(vec4(c, 1.0));
}
"""

_STILL = r"""
out vec4 fragColor;

void main() {
    vec2 uv = vUV.st;
    float x = (uv.x + VIEW_OFFSET) / VIEW_COUNT;
    float band = uv.y - 0.43 - 0.13 * sin(6.2831853 * (x + 0.08));
    float glow = exp(-37.0 * band * band);
    float edge = smoothstep(0.03, 0.21, uv.y) * (1.0 - smoothstep(0.82, 1.0, uv.y));
    float blue = 0.5 + 0.5 * cos(6.2831853 * (x - 0.22));
    vec3 ink = mix(vec3(0.040, 0.18, 0.20), vec3(0.060, 0.095, 0.23), blue);
    vec3 color = vec3(0.022, 0.032, 0.052) + ink * (0.15 + 0.65 * glow * edge);
    fragColor = TDOutputSwizzle(vec4(color, 1.0));
}
"""


def card_source(surface):
    accent = _ACCENTS[surface]
    rows = [row for letter in surface for row in _GLYPHS[letter]]
    definitions = (
        f"const vec3 ACCENT = vec3({accent[0]}, {accent[1]}, {accent[2]});\n"
        f"const int LABEL_W = {6 * len(surface) - 1};\n"
        f"const uint LETTER_ROWS[{len(rows)}] = uint[]({', '.join(f'{row}u' for row in rows)});\n"
    )
    return definitions + _CARD


def standby_source(surface):
    index = SURFACES.index(surface)
    offset, views = (0, 1) if index == 0 else (index - 1, 3)
    return (f"const float VIEW_OFFSET = {offset}.0;\n"
            f"const float VIEW_COUNT = {views}.0;\n" + _STILL)
