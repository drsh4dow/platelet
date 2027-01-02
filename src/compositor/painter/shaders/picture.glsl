#extension GL_EXT_samplerless_texture_functions : require

// What the shaders read, as picture.blood writes it. They go over a picture in tiles of 8x8 pixels: sort.comp
// lists each tile for one of the others, which then draw.

struct Item {
    ivec4 to;
    ivec4 seen;
    ivec4 from;
    ivec4 clip; // The outline that cuts a surface, or both shadows of an edge.
    uint kind;
    uint argb;
    uint width;
    uint opacity;
};

struct List {
    uint across, down, deep; // How many groups go over it.
    uint count;
};

layout(set = 0, binding = 0) uniform writeonly image2D frame;
layout(std430, set = 0, binding = 1) PICTURE_ACCESS buffer Picture {
    uint turn;
    uint count;
    uint bar;
    uint sign_x;
    uint sign_y;
    uint dot_size;
    uint letters;
    uint numbered; // Bit zero marks a numbered pattern; higher bits hold blur depth.
    uvec4 glyphs[11];
    uvec4 tiles[8];
    ivec4 areas[8];
    Item items[256];
    uint sizes[24];
    List plain;
    List scene;
    List glass;
    uint marks[256]; // How plain each item is.
    // Three words for each tile of the picture. In the first third the tiles for scene.comp begin at the front and those for
    // glass.comp at the back: the area in the top bits, then the row and the column of the tile in it. Behind that the tiles
    // for plain.comp follow, each with a second word: the numbers of the front and the back item, and how many show.
    uint rest[];
} p;
layout(set = 0, binding = 2) uniform texture2D textures[256];

layout(local_size_x = 8, local_size_y = 8) in;

// A tile has 12 bits for its row and for its column. So many groups lie side by side, because a card takes no more than 65535 in one
// direction. An image of 16384 by 16384 has 64 times as many tiles.
const uint ACROSS = 128u;

ivec2 in_area_of(uint tile) { return ivec2(tile & 4095u, tile >> 12 & 4095u) * 8 + ivec2(gl_LocalInvocationID.xy); }

const uint PATTERN = 0u, COLOR = 1u, BORDER = 2u, EXACT = 3u, STRETCHED = 4u, BACKDROP = 5u, ROUNDED = 6u, EDGE = 7u;


vec4 texel(uint i, ivec2 at) { return any(greaterThanEqual(at, textureSize(textures[i], 0))) ? vec4(0.0) : texelFetch(textures[i], at, 0); }


int corner_of(ivec2 size, int radius) { return min(radius, min(size.x, size.y) / 2); }

// Whether both ends of a tile, and all between them, lie in the middle of an edge, which shows nothing.
bool in_middle(Item item, ivec2 low, ivec2 high) {
    ivec2 near = min(low - item.to.xy, item.to.xy + item.to.zw - 1 - high);
    return min(near.x, near.y) >= int(item.width) && max(near.x, near.y) >= corner_of(item.to.zw, item.from.y);
}

bool on_edge(ivec4 to, uint width, ivec2 seen) {
    ivec2 at = seen - to.xy, edge = min(at, to.zw - 1 - at);
    int distance = min(edge.x, edge.y);
    return distance < 0 || uint(distance) < width;
}

ivec2 upright(ivec2 held, ivec2 size) {
    if (p.turn == 1u) return ivec2(size.y - 1 - held.y, held.x);
    if (p.turn == 2u) return size - 1 - held;
    if (p.turn == 3u) return ivec2(held.y, size.x - 1 - held.x);
    return held;
}

// Bit by bit, which items a tile can show. The lanes share the search: a full picture has 256 items, and a tile few.
shared uint near[8];

void find_near(ivec2 low, ivec2 high) {
    if (gl_LocalInvocationIndex < 8u) near[gl_LocalInvocationIndex] = 0u;
    barrier();
    for (uint i = gl_LocalInvocationIndex; i < p.count; i += 64u) {
        ivec4 seen = p.items[i].seen;
        if (any(greaterThan(seen.xy, high)) || any(lessThanEqual(seen.xy + seen.zw, low))) continue;
        Item item = p.items[i];
        if (item.kind == BORDER && !on_edge(item.to, item.width, low) && !on_edge(item.to, item.width, high)) continue;
        if (item.kind == EDGE && in_middle(item, low, high)) continue;
        atomicOr(near[i / 32u], 1u << (i % 32u));
    }
    barrier();
}
