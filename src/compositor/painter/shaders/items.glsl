#extension GL_EXT_control_flow_attributes : require

// How each kind of item looks, for scene.comp and glass.comp.

#define PICTURE_ACCESS readonly
#include "picture.glsl"

const uint WHITE = 0xFFFFFFu;
const uint COLORS[8] = uint[](0xFFFF00u, 0x00FFFFu, 0x00FF00u, 0xFF00FFu, 0xFF0000u, 0x0000FFu, 0x000000u, 0x808080u);
const uint BAR = 64u;
const uint ROWS = 17u;
const uvec2 ARROW = uvec2(0x8427DC4u, 1u);

uvec2 glyph(uint i) {
    uvec4 two = p.glyphs[i / 2u];
    return i % 2u == 0u ? two.xy : two.zw;
}

bool dot_at(uvec2 shape, uint column, uint row) {
    if (column >= 5u || row >= 7u) return false;
    uint bit = row * 5u + column;
    return ((bit < 32u ? shape.x >> bit : shape.y >> (bit - 32u)) & 1u) == 1u;
}

uint pattern(uvec2 at, uvec2 size) {
    if (at.x == 0u || at.y == 0u || at.x == size.x - 1u || at.y == size.y - 1u) return WHITE;
    if ((p.numbered & 1u) != 0u) {
        if (at.x >= 32u && at.x < 512u && at.y >= 32u && at.y < 88u) {
            uint col = (at.x - 32u) / 8u;
            return dot_at(glyph(12u + col / 6u), col % 6u, (at.y - 32u) / 8u) ? WHITE : 0u;
        }
        if (at.x >= 32u && at.x < 160u && at.y >= 112u && at.y < 120u) {
            uint i = (at.x - 32u) / 8u;
            return p.tiles[i / 4u][i % 4u];
        }
        if (size.x >= 160u && size.y >= 40u && at.x >= size.x - 160u && at.x < size.x - 32u &&
            at.y >= size.y - 40u && at.y < size.y - 32u) {
            uint i = (at.x - (size.x - 160u)) / 8u;
            return p.tiles[4u + i / 4u][i % 4u];
        }
    }
    uint columns = max(p.letters, 1u) * 6u + 1u;
    if (at.x >= p.sign_x && at.y >= p.sign_y) {
        uint column = (at.x - p.sign_x) / p.dot_size, row = (at.y - p.sign_y) / p.dot_size;
        if (column < columns && row < ROWS) {
            uint left = (columns - 5u) / 2u;
            bool lit = row > 8u
                ? column > 0u && dot_at(glyph((column - 1u) / 6u), (column - 1u) % 6u, row - 9u)
                : row > 0u && column >= left && dot_at(ARROW, column - left, row - 1u);
            return lit ? WHITE : 0u;
        }
    }
    if (at.x >= p.bar && at.x < p.bar + BAR) return WHITE;
    return at.y < size.y / 3u * 2u ? COLORS[at.x * 8u / size.x] : at.x * 256u / size.x * 0x010101u;
}

vec4 stretched(uint i, vec2 at, ivec4 to, ivec4 from) {
    vec2 center = (vec2(from.xy) + (at + 0.5) * vec2(from.zw) / vec2(to.zw)) / 256.0 - 0.5;
    ivec2 low = ivec2(floor(center));
    vec2 share = center - vec2(low);
    ivec2 first = from.xy / 256, last = (from.xy + from.zw + 255) / 256 - 1;
    ivec2 a = clamp(low, first, last), b = clamp(low + 1, first, last);
    vec4 above = mix(texel(i, a), texel(i, ivec2(b.x, a.y)), share.x);
    vec4 below = mix(texel(i, ivec2(a.x, b.y)), texel(i, b), share.x);
    return mix(above, below, share.y);
}

// How far the middle of a pixel lies inside an outline with round corners.
float depth_in(ivec2 at, ivec2 size, float radius) {
    vec2 middle = vec2(size) * 0.5;
    float round_to = min(radius, min(middle.x, middle.y));
    vec2 reach = abs(vec2(at) + 0.5 - middle) - middle + round_to;
    return round_to - length(max(reach, 0.0)) - min(max(reach.x, reach.y), 0.0);
}

// What share of a cut item shows at a pixel. The cut lies half a pixel further in than the line over it.
float share_of(Item item, ivec2 seen) {
    int radius = item.kind == COLOR || item.kind == EXACT || item.kind == STRETCHED ? int(item.width >> 8) : 0;
    if (radius == 0) return 1.0;
    ivec2 at = seen - item.clip.xy, near = min(at, item.clip.zw - 1 - at);
    if (max(near.x, near.y) >= corner_of(item.clip.zw, radius)) return 1.0;
    return clamp(depth_in(at, item.clip.zw, float(radius)), 0.0, 1.0);
}

// How much of a soft edge lies before x, in deviations.
vec4 before(vec4 x) {
    vec4 a = abs(x) * 0.7071067811865476;
    vec4 d = 1.0 + a * (0.278393 + a * (0.230389 + a * (0.000972 + a * 0.078108)));
    vec4 rest = 0.5 / (d * d * d * d);
    return mix(1.0 - rest, rest, lessThan(x, vec4(0.0)));
}

float sides(vec2 at, vec2 size, float soft) {
    vec4 b = before(vec4(at, at - size) / soft);
    return (b.x - b.z) * (b.y - b.w);
}

// Far softer than the corners are round: a sharp rectangle, less what the four corners lack, each at one point.
float wide_shadow(vec2 at, vec2 size, float radius, float soft) {
    float twice = 2.0 * soft * soft;
    vec2 in_corner = size * 0.5 - 0.2234 * radius, off = abs(at - size * 0.5), close = off - in_corner, far = off + in_corner;
    vec2 near = exp(-close * close / twice) + exp(-far * far / twice);
    return max(sides(at, size, soft) - 0.2146018366 * radius * radius / (3.141592653589793 * twice) * near.x * near.y, 0.0);
}

// About as soft as the corners are round. Beside a corner it is added up row by row, elsewhere the sides suffice.
float close_shadow(vec2 at, vec2 size, float radius, float soft) {
    float reach = 3.0 * soft;
    vec2 from = min(at, size - at);
    if (min(from.x, from.y) < -reach) return 0.0;
    if (max(from.x, from.y) > radius + reach) return sides(at, size, soft);
    float first = max(at.y - reach, 0.0), last = min(at.y + reach, size.y), step_by = (last - first) / 10.0, sum = 0.0;
    // Unrolled it is no faster, and drivers take a quarter longer to compile the shader.
    [[dont_unroll]] for (int k = 0; k < 10; k++) {
        float row = first + step_by * (float(k) + 0.5);
        float up = max(max(radius - row, row - size.y + radius), 0.0);
        float across = size.x * 0.5 - radius + sqrt(max(radius * radius - up * up, 0.0)), d = (at.y - row) / soft, x = at.x - size.x * 0.5;
        vec4 b = before(vec4(x + across, x - across, 0.0, 0.0) / soft);
        sum += exp(-d * d * 0.5) * (b.x - b.y);
    }
    return sum * step_by / (soft * 2.5066282746);
}

// The line just inside an outline and both shadows outside of it.
vec4 edge(Item item, ivec2 at) {
    float deep = depth_in(at, item.to.zw, float(item.from.y)), shape = clamp(deep + 0.5, 0.0, 1.0);
    vec4 line = unpackUnorm4x8(item.argb).zyxw * (shape - clamp(deep - float(item.width) + 0.5, 0.0, 1.0));
    if (shape == 1.0) return line;
    vec2 size = vec2(item.to.zw), middle = vec2(at) + 0.5;
    float radius = min(float(item.from.x), min(size.x, size.y) * 0.5);
    vec4 shades = vec4(item.clip) / 256.0;
    float wide = float(item.from.z & 255) / 255.0 * wide_shadow(middle - vec2(0.0, shades.x), size, radius, shades.y);
    float close = float(item.from.z >> 8) / 255.0 * close_shadow(middle - vec2(0.0, shades.z), size, radius, shades.w);
    return line + vec4(0.0, 0.0, 0.0, (1.0 - shape) * (1.0 - (1.0 - wide) * (1.0 - close)));
}

// An area with a line just inside its edge. The texture part holds the radius and both halves of the line's color.
vec4 rounded(Item item, ivec2 at) {
    vec2 middle = vec2(item.to.zw) * 0.5;
    float radius = min(float(item.from.x), min(middle.x, middle.y));
    vec2 reach = abs(vec2(at) + 0.5 - middle) - middle + radius;
    float depth = radius - length(max(reach, 0.0)) - min(max(reach.x, reach.y), 0.0);
    float shape = clamp(depth + 0.5, 0.0, 1.0), inner = clamp(depth - float(item.width) + 0.5, 0.0, 1.0);
    uint line = uint(item.from.y) << 16 | uint(item.from.z);
    return mix(unpackUnorm4x8(line), unpackUnorm4x8(item.argb), inner).zyxw * shape;
}

// What the backdrop shows at this pixel. Only glass.comp works it out.
vec3 behind = vec3(0.0);

vec4 color(uint i, ivec2 seen) {
    Item item = p.items[i];
    if (item.kind == BACKDROP) return vec4(behind, 1.0);
    ivec2 at = seen - item.to.xy;
    if (item.kind == PATTERN) return unpackUnorm4x8(0xFF000000u | pattern(uvec2(at), uvec2(item.to.zw))).zyxw;
    if (item.kind == COLOR || item.kind == BORDER) return unpackUnorm4x8(item.argb).zyxw;
    if (item.kind == ROUNDED) return rounded(item, at);
    if (item.kind == EDGE) return edge(item, at);
    // Texture entries reuse the border width for the buffer transform and
    // whether to trim or repeat the final sample at either shared edge.
    uint flags = item.width & 255u;
    ivec2 size = item.to.zw;
    if (flags != 0u) {
        ivec2 source = ((flags & 1u) != 0u ? item.from.wz : item.from.zw) / 256;
        if ((flags & 8u) != 0u) size.x = max(1, source.x);
        if ((flags & 16u) != 0u) size.y = max(1, source.y);
        at = min(at, size - 1);
        if ((flags & 4u) != 0u) at.x = size.x - 1 - at.x;
        uint turn = flags & 3u;
        if (turn == 1u) at = ivec2(at.y, size.x - 1 - at.x);
        if (turn == 2u) at = size - 1 - at;
        if (turn == 3u) at = ivec2(size.y - 1 - at.y, at.x);
        if ((turn & 1u) != 0u) size = size.yx;
    }
    if (item.kind == EXACT) return texel(i, at + item.from.xy / 256);
    return stretched(i, vec2(at), ivec4(0, 0, size), item.from);
}

bool inside(ivec2 at, ivec4 box) {
    return all(greaterThanEqual(at, box.xy)) && all(lessThan(at, box.xy + box.zw));
}

// What one item adds to a pixel behind `sum`.
vec4 add(vec4 sum, uint i, ivec2 at) {
    if (!inside(at, p.items[i].seen)) return sum;
    Item item = p.items[i];
    if (item.kind == BORDER && !on_edge(item.to, item.width, at)) return sum;
    if (item.kind == EDGE && in_middle(item, at, at)) return sum;
    return sum + (1.0 - sum.a) * float(item.opacity & 255u) / 255.0 * share_of(item, at) * color(i, at);
}

// The items from `first` up to `end`, in front of `base`. A covered pixel needs no more samples.
vec3 compose(uint first, uint end, ivec2 at, vec3 base) {
    vec4 sum = vec4(0.0);
    for (uint i = end; i-- > first && sum.a < 0.9999;) sum = add(sum, i, at);
    return sum.rgb + (1.0 - sum.a) * base;
}

// The same for all items from `start` that this tile can show.
vec3 compose_near(uint start, ivec2 at, vec3 base) {
    vec4 sum = vec4(0.0);
    for (uint word = (p.count + 31u) / 32u; word > start / 32u && sum.a < 0.9999;) {
        word--;
        uint from = word == start / 32u ? start % 32u : 0u;
        for (uint left = near[word] >> from << from; left != 0u && sum.a < 0.9999;) {
            uint bit = uint(findMSB(left));
            left ^= 1u << bit;
            sum = add(sum, word * 32u + bit, at);
        }
    }
    return sum.rgb + (1.0 - sum.a) * base;
}
