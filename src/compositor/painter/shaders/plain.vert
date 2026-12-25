#version 450

struct Item {
    ivec4 to;
    ivec4 seen;
    ivec4 from;
    uint kind;
    uint argb;
    uint width;
    uint opacity;
};
// Its left, top, right and bottom edge, from -1 to 1 across the image, and which texel is at the image's first pixel.
struct Quad {
    vec4 edges;
    ivec2 shift;
    uint item;
};

layout(std430, set = 0, binding = 1) readonly buffer Picture {
    uint turn;
    uint count;
    uint bar;
    uint sign_x;
    uint sign_y;
    uint dot_size;
    uint letters;
    uvec4 glyphs[6];
    ivec4 areas[16];
    Quad quads[8];
    Item items[256];
} p;
layout(push_constant) uniform Which { uint area; };
layout(location = 0) flat out uint item;
layout(location = 1) flat out ivec2 shift;

void main() {
    Quad q = p.quads[area];
    item = q.item;
    shift = q.shift;
    gl_Position = vec4((gl_VertexIndex & 1) == 0 ? q.edges.x : q.edges.z, gl_VertexIndex < 2 ? q.edges.y : q.edges.w, 0.0, 1.0);
}
